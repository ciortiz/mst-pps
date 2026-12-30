"""Exercise configuration parsing without using the local configuration."""

from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import unittest


class ConfigTest(unittest.TestCase):
    def test_optional_quotes(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / 'shared/config.py'
            script.parent.mkdir()
            source = Path(__file__).resolve().parents[1] / 'shared/config.py'
            script.write_bytes(source.read_bytes())
            for q in ('', "'", '"'):
                (root / 'config.ini').write_text(
                        '[application]\n'
                        f'test_mode = {q}no{q}\n'
                        '[hardware]\n'
                        f'plc_multicast = {q}tcp://localhost:5555{q}\n'
                        f'generator_ip_address = {q}127.0.0.1{q}\n'
                        f'generator_port = {q}2000{q}\n'
                )
                with (root / 'config.ini').open('a') as ini:
                    ini.write(f'[mdsplus]\narchive_server = {q}archive{q}\n')
                cfg = run_path(str(script))
                self.assertEqual(cfg['ARCHIVE_SERVER'], 'archive')
                self.assertFalse(cfg['TEST_MODE'])
                self.assertEqual(cfg['GENERATOR_PORT'], 2000)
                self.assertEqual(cfg['GENERATOR_IP_ADDRESS'], '127.0.0.1')
                self.assertEqual(cfg['PLC_MULTICAST'], 'tcp://localhost:5555')
