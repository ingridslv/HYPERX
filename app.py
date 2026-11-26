from concurrent.futures import ThreadPoolExecutor
from time import monotonic
import argparse
import tkinter as tk
from tkinter import colorchooser, messagebox, simpledialog, ttk

from engine import KEYS, Ripple, Settings, rgb
from profiles import Profiles
from windows import RawInput, apply_static_profile, diagnose


BG = '#14131c'
PANEL = '#1e1c29'
KEY = '#2a2738'
TEXT = '#f5f0ff'
MUTED = '#c6badc'
ACCENT = '#aa88ff'
CONTROLS = (
    ('speed', 'Velocidade', 5, 32, 0.5),
    ('intensity', 'Brilho', 0.1, 1, 0.05),
    ('decay', 'Dissipação', 0.3, 4, 0.1),
    ('width', 'Largura', 0.25, 3, 0.05),
    ('duration', 'Duração (s)', 0.2, 3, 0.05),
    ('sensitivity', 'Sensibilidade', 0, 1, 0.05),
)


class Studio:
    def __init__(self, root):
        self.root = root
        self.model = Ripple()
        self.profiles = Profiles()
        self.selected = tk.StringVar(value=next(iter(self.profiles.items)))
        self.colors = {}
        self.fields = {}
        self.tiles = {}
        self.last_frame = {}
        self.last_press = {}
        self.status = tk.StringVar(value='Verificando conexão USB…')
        self.input_status = tk.StringVar(value='')
        self.selection = tk.StringVar(value='Selecione uma tecla para testar.')
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.raw = None
        self.frame_job = None
        self.diagnostic_job = None
        self.build()
        self.load()
        root.update_idletasks()
        try:
            self.raw = RawInput()
            self.input_status.set('Entrada do MKW100 ativa em segundo plano')
        except OSError:
            self.input_status.set('Entrada bruta indisponível. Clique nas teclas da prévia.')
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.refresh()
        self.draw()

    def label(self, parent, **kwargs):
        return tk.Label(parent, bg=parent.cget('bg'), fg=TEXT, **kwargs)

    def button(self, parent, caption, action):
        return tk.Button(parent, text=caption, command=action, bg=KEY, fg=TEXT,
                         activebackground='#433760', activeforeground=TEXT,
                         relief='flat', cursor='hand2', padx=10, pady=5)

    def build(self):
        root = self.root
        root.title('HyperX Ripple Studio')
        root.geometry('1100x730')
        root.minsize(720, 680)
        root.configure(bg=BG, padx=22, pady=14)
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('TCombobox', fieldbackground=KEY, background=KEY,
                        foreground=TEXT, arrowcolor=ACCENT)
        style.map('TCombobox', fieldbackground=[('readonly', KEY)],
                  foreground=[('readonly', TEXT)])
        self.label(root, text='HyperX Ripple Studio', font=('Segoe UI', 24, 'bold')).pack(anchor='w')
        self.label(root, textvariable=self.status).pack(anchor='w')
        self.label(root, textvariable=self.input_status).pack(anchor='w')
        self.canvas = tk.Canvas(root, height=260, background=PANEL, highlightthickness=0)
        self.canvas.pack(fill='x', pady=(12, 6))
        self.canvas.bind('<Configure>', self.layout)
        self.label(root, textvariable=self.selection).pack(anchor='w')
        bar = tk.Frame(root, bg=BG)
        bar.pack(fill='x', pady=8)
        self.button(bar, 'Testar Ripple', lambda: self.press(0x22)).pack(side='left')
        self.button(bar, 'Verificar teclado', self.refresh).pack(side='left', padx=6)
        self.button(bar, 'Aplicar cor estática', self.apply_color).pack(side='left', padx=6)
        self.label(bar, text='Primária e secundária na prévia').pack(side='left', padx=8)

        panel = tk.Frame(root, bg=PANEL, padx=12, pady=8)
        panel.pack(fill='x')
        self.label(panel, text='Efeito · Ripple', font=('Segoe UI', 12, 'bold')).grid(row=0, column=0, sticky='w')
        for column in range(3):
            panel.columnconfigure(column, weight=1)
        for i, (name, caption, low, high, step) in enumerate(CONTROLS):
            field = tk.DoubleVar()
            self.fields[name] = field
            tk.Scale(panel, label=caption, variable=field, from_=low, to=high,
                     resolution=step, orient='horizontal', bg=PANEL, fg=TEXT,
                     activebackground=ACCENT, troughcolor=KEY, highlightthickness=0,
                     sliderrelief='flat').grid(row=1 + i // 3, column=i % 3, sticky='ew', padx=5)
        for i, (field, caption) in enumerate((('primary', 'Cor primária'), ('secondary', 'Cor secundária'))):
            button = self.button(panel, caption, lambda name=field: self.pick(name))
            button.grid(row=3, column=i, sticky='w', padx=5, pady=5)
            self.colors[field] = button

        profile_bar = tk.Frame(root, bg=BG)
        profile_bar.pack(fill='x', pady=10)
        self.label(profile_bar, text='Perfil').pack(side='left', padx=(0, 7))
        self.combo = ttk.Combobox(profile_bar, textvariable=self.selected, state='readonly', width=18)
        self.combo.pack(side='left')
        self.combo.bind('<<ComboboxSelected>>', lambda _: self.load())
        for caption, action in [('Novo', self.create), ('Salvar', self.save),
                                ('Renomear', self.rename), ('Excluir', self.delete)]:
            self.button(profile_bar, caption, action).pack(side='left', padx=3)

    def layout(self, event):
        self.canvas.delete('all')
        self.tiles.clear()
        self.last_frame.clear()
        unit = min((event.width - 24) / 23, (event.height - 16) / 6.4)
        offset = (event.width - 22.8 * unit) / 2
        top = (event.height - 6.4 * unit) / 2
        for key in KEYS:
            x, y = offset + key.x * unit, top + key.y * unit
            tag = f'key-{key.scan}'
            x2, y2 = x + key.width * unit - 3, y + unit - 3
            self.tiles[key.scan] = self.canvas.create_rectangle(
                x, y, x2, y2, outline='#514666', fill=KEY, tags=(tag,))
            self.canvas.create_text((x+x2)/2, (y+y2)/2, text=key.label,
                                    fill=TEXT, font=('Segoe UI', max(7, int(unit * .23))), tags=(tag,))
            self.canvas.tag_bind(tag, '<Button-1>',
                                 lambda _, item=key: self.click(item))

    def click(self, key):
        self.selection.set(f'{key.label} · código físico {key.scan:03X}')
        self.press(key.scan)

    def settings(self):
        return Settings(**{name: field.get() for name, field in self.fields.items()},
                        **{name: button.cget('bg') for name, button in self.colors.items()})

    def load(self):
        self.combo['values'] = tuple(self.profiles.items)
        profile = self.profiles.items[self.selected.get()]
        for name, field in self.fields.items():
            field.set(getattr(profile, name))
        for name, button in self.colors.items():
            button.configure(bg=getattr(profile, name), fg='#14131c')

    def pick(self, name):
        button = self.colors[name]
        _, color = colorchooser.askcolor(button.cget('bg'), parent=self.root)
        if color:
            button.configure(bg=color)
            self.press(0x22)

    def persist(self):
        try:
            self.profiles.save()
        except OSError as error:
            messagebox.showerror('Perfis', str(error), parent=self.root)

    def save(self):
        self.profiles.items[self.selected.get()] = self.settings()
        self.persist()

    def prompt(self):
        name = simpledialog.askstring('Perfil', 'Nome do perfil', parent=self.root)
        if name and name.strip() not in self.profiles.items:
            return name.strip()
        return None

    def create(self):
        name = self.prompt()
        if name:
            self.profiles.items[name] = self.settings()
            self.selected.set(name)
            self.load()
            self.persist()

    def rename(self):
        name = self.prompt()
        if name:
            self.profiles.items.pop(self.selected.get())
            self.profiles.items[name] = self.settings()
            self.selected.set(name)
            self.load()
            self.persist()

    def delete(self):
        if len(self.profiles.items) <= 1:
            return
        if messagebox.askyesno('Perfil', 'Excluir o perfil selecionado?', parent=self.root):
            del self.profiles.items[self.selected.get()]
            self.selected.set(next(iter(self.profiles.items)))
            self.load()
            self.persist()

    def press(self, scan):
        now = monotonic()
        settings = self.settings()
        if now - self.last_press.get(scan, -1) >= (1 - settings.sensitivity) * 0.18:
            self.last_press[scan] = now
            self.model.press(scan, now, settings)

    def draw(self):
        if self.raw:
            for scan in self.raw.drain():
                self.press(scan)
            if self.raw.errors:
                self.input_status.set(f'Falha de leitura do teclado: {self.raw.errors.pop()}')
                self.raw.errors.clear()
        frame = self.model.frame(monotonic())
        for scan in frame.keys() | self.last_frame.keys():
            color = frame.get(scan)
            if color != self.last_frame.get(scan) and scan in self.tiles:
                fill = '#%02x%02x%02x' % tuple(min(255, c + b) for c, b in zip(color, (42, 39, 56))) if color else KEY
                self.canvas.itemconfigure(self.tiles[scan], fill=fill)
        self.last_frame = frame
        self.frame_job = self.root.after(16, self.draw)

    def apply_color(self):
        if self.diagnostic_job is not None:
            return
        if messagebox.askyesno('Perfil do teclado',
                               'Aplicar a cor primária substitui o perfil de iluminação no teclado. Continuar?',
                               parent=self.root):
            self.status.set('Enviando perfil de iluminação…')
            self.diagnostic_job = self.pool.submit(apply_static_profile, rgb(self.settings().primary))
            self.check()

    def refresh(self):
        if self.diagnostic_job is None:
            self.status.set('Verificando conexão USB…')
            self.diagnostic_job = self.pool.submit(diagnose)
            self.check()

    def check(self):
        if not self.diagnostic_job.done():
            self.root.after(80, self.check)
            return
        try:
            self.status.set(self.diagnostic_job.result())
        except Exception as error:
            self.status.set(f'Diagnóstico USB indisponível: {error}')
        finally:
            self.diagnostic_job = None

    def close(self):
        if self.raw:
            self.raw.close()
        if self.frame_job:
            self.root.after_cancel(self.frame_job)
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


def assert_preview(studio):
    if not {0x22, 0x23}.issubset(studio.last_frame):
        raise RuntimeError('A prévia não recebeu os eventos do teclado.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--diagnostico', action='store_true')
    parser.add_argument('--teste-janela', action='store_true')
    args = parser.parse_args()
    if args.diagnostico:
        print(diagnose())
        return
    root = tk.Tk()
    studio = Studio(root)
    if args.teste_janela:
        assert studio.raw is not None, studio.input_status.get()
        root.after(100, lambda: studio.raw.events.extend((0x22, 0x23)))
        root.after(300, lambda: assert_preview(studio))
        root.after(900, studio.close)
    root.mainloop()


if __name__ == '__main__':
    main()
