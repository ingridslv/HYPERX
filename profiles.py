from dataclasses import asdict
import json
from pathlib import Path
import os

from engine import Settings

PATH = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'HyperX Ripple Studio' / 'profiles.json'


class Profiles:
    def __init__(self, path=PATH):
        self.path = path
        self.items = {'Padrão': Settings()}
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            if isinstance(data, dict) and data:
                self.items = {name: Settings(**settings) for name, settings in data.items()}
        except (OSError, ValueError, TypeError):
            pass

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        temporary.write_text(json.dumps({name: asdict(settings)
                                         for name, settings in self.items.items()},
                                        ensure_ascii=False, indent=2), encoding='utf-8')
        temporary.replace(self.path)
