import json
from pathlib import Path


def static_reports(color):
    if len(color) != 3 or any(not isinstance(channel, int) or not 0 <= channel <= 255 for channel in color):
        raise ValueError('Use três canais RGB entre 0 e 255.')
    path = Path(__file__).with_name('profile_reports.json')
    reports = [bytearray.fromhex(item) for item in json.loads(path.read_text(encoding='ascii'))]
    if (len(reports) != 17 or any(len(report) != 64 for report in reports)
            or reports[0][:2] != b'\x04\x0a' or reports[15][-2:] != b'\xaa\x55'
            or reports[16][:2] != b'\x04\x02'):
        raise ValueError('A sequência HID difere da captura validada.')
    for report in reports[6:15]:
        if report[::4] != bytes([0x80] * 16):
            raise ValueError('Tabela de cores HID inválida.')
        for offset in range(0, 64, 4):
            if any(report[offset + 1:offset + 4]):
                report[offset + 1:offset + 4] = bytes(color)
    return tuple(bytes([0]) + report for report in reports)
