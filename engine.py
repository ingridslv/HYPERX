from dataclasses import dataclass
from math import exp, hypot


@dataclass(frozen=True)
class Key:
    scan: int
    label: str
    x: float
    y: float
    width: float = 1


def row(y, start, entries):
    keys = []
    x = start
    for scan, label, width in entries:
        if scan:
            keys.append(Key(scan, label, x, y, width))
        x += width
    return keys


def keys_from(start, labels):
    return [(start + i, label, 1) for i, label in enumerate(labels)]


KEYS = (
    [Key(1, 'Esc', 0, 0)]
    + row(0, 2, keys_from(0x3B, ['F1', 'F2', 'F3', 'F4']))
    + row(0, 6.5, keys_from(0x3F, ['F5', 'F6', 'F7', 'F8']))
    + row(0, 11, keys_from(0x43, ['F9', 'F10']) + [(0x57, 'F11', 1), (0x58, 'F12', 1)])
    + row(0, 15.4, [(0x137, 'Prt', 1), (0x46, 'Scr', 1), (0x245, 'Pause', 1)])
    + row(1.4, 0, keys_from(0x29, ['`']) + keys_from(2, '1234567890-=')
          + [(0x0E, 'Backspace', 2)])
    + row(2.4, 0, [(0x0F, 'Tab', 1.5)] + keys_from(0x10, 'QWERTYUIOP[]')
          + [(0x2B, '\\', 1.5)])
    + row(3.4, 0, [(0x3A, 'Caps', 1.75)] + keys_from(0x1E, "ASDFGHJKL;'")
          + [(0x1C, 'Enter', 2.25)])
    + row(4.4, 0, [(0x2A, 'Shift', 1.25), (0x56, '< >', 1)]
          + keys_from(0x2C, 'ZXCVBNM,./') + [(0x36, 'Shift', 2.75)])
    + row(5.4, 0, [(0x1D, 'Ctrl', 1.25), (0x15B, 'Win', 1.25),
                   (0x38, 'Alt', 1.25), (0x39, 'Espaço', 6.25),
                   (0x138, 'Alt', 1.25), (0x15C, 'Win', 1.25),
                   (0x15D, 'Menu', 1.25), (0x11D, 'Ctrl', 1.25)])
    + row(1.4, 15.4, [(0x152, 'Ins', 1), (0x147, 'Home', 1), (0x149, 'PgUp', 1)])
    + row(2.4, 15.4, [(0x153, 'Del', 1), (0x14F, 'End', 1), (0x151, 'PgDn', 1)])
    + row(4.4, 16.4, [(0x148, '↑', 1)])
    + row(5.4, 15.4, [(0x14B, '←', 1), (0x150, '↓', 1), (0x14D, '→', 1)])
    + row(1.4, 18.8, [(0x45, 'Num', 1), (0x135, '/', 1), (0x37, '*', 1), (0x4A, '−', 1)])
    + row(2.4, 18.8, [(0x47, '7', 1), (0x48, '8', 1), (0x49, '9', 1), (0x4E, '+', 1)])
    + row(3.4, 18.8, [(0x4B, '4', 1), (0x4C, '5', 1), (0x4D, '6', 1)])
    + row(4.4, 18.8, [(0x4F, '1', 1), (0x50, '2', 1), (0x51, '3', 1), (0x11C, 'Enter', 1)])
    + row(5.4, 18.8, [(0x52, '0', 2), (0x53, '.', 1)])
)


@dataclass(frozen=True)
class Settings:
    primary: str = '#a177ff'
    secondary: str = '#41d8fe'
    speed: float = 17
    intensity: float = 0.9
    decay: float = 1.2
    width: float = 1
    duration: float = 1.8
    sensitivity: float = 0.8


class Ripple:
    def __init__(self, keys=KEYS):
        self.keys = {key.scan: key for key in keys}
        self.distances = {
            origin.scan: {
                key.scan: hypot(key.x + key.width / 2 - origin.x - origin.width / 2,
                                (key.y - origin.y) * 1.06)
                for key in keys
            }
            for origin in keys
        }
        self.waves = []

    def press(self, scan, now, settings):
        if scan in self.keys:
            self.waves.append((scan, now, settings))
            self.waves = self.waves[-32:]

    def frame(self, now):
        self.waves = [wave for wave in self.waves if now - wave[1] < wave[2].duration]
        colors = {}
        for origin, start, settings in self.waves:
            age = max(0, now - start)
            radius = age * settings.speed
            fade = (1 - age / settings.duration) ** settings.decay
            base = rgb(settings.primary)
            edge = rgb(settings.secondary)
            for scan, distance in self.distances[origin].items():
                position = (distance - radius) / settings.width
                power = exp(-position * position / 2) * fade * settings.intensity
                if power < 0.012:
                    continue
                blend = min(1, distance / (settings.speed * settings.duration))
                color = tuple(round((a + (b - a) * blend) * power)
                              for a, b in zip(base, edge))
                current = colors.get(scan, (0, 0, 0))
                colors[scan] = tuple(min(255, a + b) for a, b in zip(current, color))
        return colors


def rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
