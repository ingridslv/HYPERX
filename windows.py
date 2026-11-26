from collections import deque
import ctypes as c
from ctypes import wintypes as w
import re
import subprocess

DEVICE = 'VID_03F0&PID_0B8F'
user = c.WinDLL('user32', use_last_error=True)
kernel = c.WinDLL('kernel32', use_last_error=True)
hid = c.WinDLL('hid', use_last_error=True)
ULONG_PTR = c.c_size_t
LRESULT = c.c_ssize_t
WNDPROC = c.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)


class DeviceRegistration(c.Structure):
    _fields_ = [('usage_page', w.USHORT), ('usage', w.USHORT),
                ('flags', w.DWORD), ('target', w.HWND)]


class Header(c.Structure):
    _fields_ = [('kind', w.DWORD), ('size', w.DWORD),
                ('device', w.HANDLE), ('param', w.WPARAM)]


class Keyboard(c.Structure):
    _fields_ = [('scan', w.USHORT), ('flags', w.USHORT),
                ('reserved', w.USHORT), ('key', w.USHORT),
                ('message', w.UINT), ('extra', w.ULONG)]


def bind(library, name, result, *args):
    method = getattr(library, name)
    method.restype = result
    method.argtypes = args
    return method


class WindowClass(c.Structure):
    _fields_ = [('style', w.UINT), ('procedure', WNDPROC),
                ('class_extra', c.c_int), ('window_extra', c.c_int),
                ('instance', w.HINSTANCE), ('icon', w.HICON),
                ('cursor', w.HANDLE), ('background', w.HBRUSH),
                ('menu_name', w.LPCWSTR), ('class_name', w.LPCWSTR)]


register_class = bind(user, 'RegisterClassW', w.ATOM, c.POINTER(WindowClass))
unregister_class = bind(user, 'UnregisterClassW', w.BOOL, w.LPCWSTR, w.HINSTANCE)
create_window = bind(user, 'CreateWindowExW', w.HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR,
                     w.DWORD, c.c_int, c.c_int, c.c_int, c.c_int, w.HWND,
                     w.HMENU, w.HINSTANCE, c.c_void_p)
destroy_window = bind(user, 'DestroyWindow', w.BOOL, w.HWND)
default_proc = bind(user, 'DefWindowProcW', LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
module_handle = bind(kernel, 'GetModuleHandleW', w.HINSTANCE, w.LPCWSTR)
register = bind(user, 'RegisterRawInputDevices', w.BOOL, c.POINTER(DeviceRegistration), w.UINT, w.UINT)
raw_data = bind(user, 'GetRawInputData', w.UINT, w.HANDLE, w.UINT, c.c_void_p, c.POINTER(w.UINT), w.UINT)
device_info = bind(user, 'GetRawInputDeviceInfoW', w.UINT, w.HANDLE, w.UINT, c.c_void_p, c.POINTER(w.UINT))
open_file = bind(kernel, 'CreateFileW', w.HANDLE, w.LPCWSTR, w.DWORD, w.DWORD, c.c_void_p, w.DWORD, w.DWORD, w.HANDLE)
close_file = bind(kernel, 'CloseHandle', w.BOOL, w.HANDLE)
set_feature = bind(hid, 'HidD_SetFeature', c.c_ubyte, w.HANDLE, c.c_void_p, w.ULONG)
get_feature = bind(hid, 'HidD_GetFeature', c.c_ubyte, w.HANDLE, c.c_void_p, w.ULONG)
UINT_ERROR = 0xffffffff


class RawInput:
    def __init__(self):
        self.events = deque(maxlen=128)
        self.errors = deque(maxlen=8)
        self.devices = {}
        self.held = set()
        self.instance = module_handle(None)
        self.class_name = f'RippleStudioRawInput_{id(self):x}'
        self.callback = WNDPROC(self._message)
        window_class = WindowClass(procedure=self.callback, instance=self.instance,
                                   class_name=self.class_name)
        if not register_class(c.byref(window_class)):
            raise c.WinError(c.get_last_error())
        self.window = create_window(0, self.class_name, '', 0, 0, 0, 0, 0,
                                    w.HWND(-3), None, self.instance, None)
        if not self.window:
            error = c.WinError(c.get_last_error())
            unregister_class(self.class_name, self.instance)
            raise error
        registration = DeviceRegistration(1, 6, 0x2100, self.window)
        if not register(c.byref(registration), 1, c.sizeof(registration)):
            error = c.WinError(c.get_last_error())
            destroy_window(self.window)
            unregister_class(self.class_name, self.instance)
            raise error

    def drain(self):
        while self.events:
            yield self.events.popleft()

    def _device_matches(self, device):
        if device not in self.devices:
            size = w.UINT()
            device_info(device, 0x20000007, None, c.byref(size))
            name = c.create_unicode_buffer(size.value or 1)
            result = device_info(device, 0x20000007, name, c.byref(size))
            self.devices[device] = result != UINT_ERROR and DEVICE in name.value.upper()
        return self.devices[device]

    def _message(self, hwnd, message, wparam, lparam):
        try:
            if message == 0x00fe:
                self.devices.pop(lparam, None)
                self.held = {key for key in self.held if key[0] != lparam}
            elif message == 0x00ff:
                self._read(lparam)
        except Exception as error:
            self.errors.append(str(error))
        return default_proc(hwnd, message, wparam, lparam)

    def _read(self, handle):
        size = w.UINT()
        raw_data(handle, 0x10000003, None, c.byref(size), c.sizeof(Header))
        if size.value < c.sizeof(Header) + c.sizeof(Keyboard):
            return
        buffer = c.create_string_buffer(size.value)
        result = raw_data(handle, 0x10000003, buffer, c.byref(size), c.sizeof(Header))
        if result == UINT_ERROR:
            return
        header = Header.from_buffer(buffer)
        if header.kind != 1 or not header.device or not self._device_matches(header.device):
            return
        keyboard = Keyboard.from_buffer(buffer, c.sizeof(Header))
        scan = keyboard.scan | ((keyboard.flags & 6) << 7)
        if keyboard.key == 0xff or not keyboard.scan:
            return
        key = (header.device, scan)
        if keyboard.flags & 1:
            self.held.discard(key)
        elif key not in self.held:
            self.held.add(key)
            self.events.append(scan)

    def close(self):
        registration = DeviceRegistration(1, 6, 1, None)
        register(c.byref(registration), 1, c.sizeof(registration))
        destroy_window(self.window)
        unregister_class(self.class_name, self.instance)
        self.held.clear()


def run(*args):
    return subprocess.run(args, capture_output=True, text=True, errors='replace',
                          timeout=8, creationflags=subprocess.CREATE_NO_WINDOW).stdout


def diagnose():
    interfaces = run('pnputil', '/enum-interfaces', '/enabled', '/class',
                     '{4d1e55b2-f16f-11cf-88cb-001111000030}')
    match = re.search(r'\\\\\?\\hid#' + re.escape(DEVICE) + r'&MI_00\S+', interfaces, re.I)
    if not match:
        return 'MKW100 desconectado'
    processes = run('tasklist', '/fo', 'csv', '/nh').lower()
    if 'ngenuity' in processes:
        return 'MKW100 detectado · NGENUITY em execução'
    handle = open_file(match.group(), 0, 3, None, 3, 0, None)
    if handle in (None, c.c_void_p(-1).value):
        return 'MKW100 detectado · interface HID indisponível'
    try:
        report = (c.c_ubyte * 65)(0, 4, 0xe0)
        reply = (c.c_ubyte * 65)()
        if set_feature(handle, report, len(report)) and get_feature(handle, reply, len(reply)):
            if bytes(reply[:5]) == bytes.fromhex('00 04 e0 00 01'):
                return 'MKW100 conectado · consulta HID confirmada'
        return 'MKW100 detectado · consulta HID sem resposta válida'
    finally:
        close_file(handle)
def apply_static_profile(color):
    from time import sleep
    from protocol import static_reports

    reports = static_reports(color)
    if 'ngenuity' in run('tasklist', '/fo', 'csv', '/nh').lower():
        return 'Feche o NGENUITY para aplicar a cor ao teclado.'
    interfaces = run('pnputil', '/enum-interfaces', '/enabled', '/class',
                     '{4d1e55b2-f16f-11cf-88cb-001111000030}')
    match = re.search(r'\\\\\?\\hid#' + re.escape(DEVICE) + r'&MI_00\S+', interfaces, re.I)
    if not match:
        return 'MKW100 desconectado'
    handle = open_file(match.group(), 0, 3, None, 3, 0, None)
    if handle in (None, c.c_void_p(-1).value):
        raise c.WinError(c.get_last_error())
    try:
        for index, report in enumerate(reports):
            payload = (c.c_ubyte * len(report)).from_buffer_copy(report)
            if not set_feature(handle, payload, len(payload)):
                raise c.WinError(c.get_last_error())
            sleep(0.025 if index == 0 else 0.016)
            if index in (0, len(reports) - 1):
                reply = (c.c_ubyte * 65)()
                if not get_feature(handle, reply, len(reply)):
                    raise c.WinError(c.get_last_error())
                if bytes(reply[:5]) != report[:4] + b'\x01':
                    raise OSError('Resposta inesperada do MKW100.')
                if index == 0:
                    sleep(0.024)
        return 'MKW100 confirmou o envio do perfil de cor estática.'
    finally:
        close_file(handle)
