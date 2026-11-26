from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from engine import KEYS, Ripple, Settings
from profiles import Profiles
from protocol import static_reports
from tools.capture_analyzer import feature_writes, packets


class RippleTests(unittest.TestCase):
    def setUp(self):
        self.ripple = Ripple()
        self.settings = Settings(speed=10, intensity=1)

    def test_origin_and_distant_step(self):
        self.ripple.press(0x22, 0, self.settings)
        first = self.ripple.frame(0)
        later = self.ripple.frame(0.3)
        self.assertGreater(first[0x22][2], first[0x23][2])
        self.assertNotIn(0x25, first)
        self.assertGreater(later[0x25][2], later.get(0x22, (0, 0, 0))[2])

    def test_multiple_origins_and_expiry(self):
        self.ripple.press(0x22, 0, self.settings)
        self.ripple.press(0x52, 0.1, self.settings)
        self.ripple.press(0xffff, 0.1, self.settings)
        self.assertIn(0x22, self.ripple.frame(0.1))
        self.assertIn(0x52, self.ripple.frame(0.1))
        self.assertEqual(self.ripple.frame(2), {})

    def test_coordinates_and_extended_scans(self):
        self.assertEqual(len(KEYS), len({key.scan for key in KEYS}))
        self.assertTrue(all(key.width > 0 for key in KEYS))
        self.assertEqual(self.ripple.keys[0x11c].label, 'Enter')
        self.assertEqual(self.ripple.keys[0x148].label, '↑')


class ProfileTests(unittest.TestCase):
    def test_round_trip(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'profiles.json'
            profiles = Profiles(path)
            profiles.items['Roxo e ciano'] = Settings(width=2, primary='#8206aa')
            profiles.save()
            self.assertEqual(Profiles(path).items, profiles.items)


class CaptureTests(unittest.TestCase):
    def test_static_profile_preserves_commands_and_encodes_color(self):
        reports = static_reports((0, 180, 180))
        self.assertEqual(len(reports), 17)
        self.assertTrue(all(len(report) == 65 for report in reports))
        self.assertEqual(reports[6][:5], bytes((0, 0x80, 0, 180, 180)))
        self.assertEqual(reports[15][-2:], b'\xaa\x55')
        self.assertEqual(reports[-1][:3], b'\x00\x04\x02')

    def test_truncated_capture(self):
        with self.assertRaises(ValueError):
            list(packets(b'abcd'))

    def test_observed_report_types(self):
        capture = Path(__file__).resolve().parents[2] / 'PerKeyMode-Multiple_Colors.pcapng'
        if not capture.is_file():
            self.skipTest('Captura pública não disponível')
        reports = [report for _, _, report in feature_writes(capture.read_bytes())]
        blocks = [report for report in reports if report[::4] == bytes([128] * 16)]
        self.assertEqual(len(blocks), 18)
        self.assertEqual(blocks[:9], blocks[9:])
        self.assertEqual(sum(report[-2:] == b'\xaa\x55' for report in reports), 2)
        self.assertIn(bytes.fromhex('04 e0') + bytes(62), reports)


if __name__ == '__main__':
    unittest.main()
