"""Read the local PPS configuration and initialise application directories."""

from configparser import ConfigParser
from pathlib import Path
from urllib.parse import urlsplit


def unquote(value):
    """Accept a bare value or one enclosed in matching quotes."""
    value = value.strip()
    if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
        return value[1:-1].strip()
    if value.startswith(("'", '"')) or value.endswith(("'", '"')):
        raise ValueError('Unmatched quotes in PPS configuration.')
    return value


ROOT = Path(__file__).resolve().parents[1]
config = ConfigParser(interpolation = None)
local = ROOT / 'config.ini'
with (local if local.exists() else ROOT / 'config.example.ini').open() as f:
    config.read_file(f)

for section in config.sections():
    for key, value in config.items(section):
        config[section][key] = unquote(value)

TEST_MODE = config.getboolean('application', 'test_mode')
ARCHIVE_SERVER = config.get('mdsplus', 'archive_server', fallback = '')
DATA = ROOT / ('test-files' if TEST_MODE else 'files')
if TEST_MODE:
    PLC_MULTICAST = GENERATOR_IP_ADDRESS = GENERATOR_PORT = None
    DATA.mkdir(exist_ok = True)
    (DATA / 'receiver_files').mkdir(exist_ok = True)
    try:
        with (DATA / 'common.csv').open('x') as f:
            f.write('BT (ms), BT (primary kA), BP (ms), BP (primary kA)\n'
                    '-14,0,-14,0\n106,0,106,0\n')
    except FileExistsError:
        pass
else:
    hardware = config['hardware']
    PLC_MULTICAST = hardware['plc_multicast']
    GENERATOR_IP_ADDRESS = hardware['generator_ip_address']
    GENERATOR_PORT = hardware.getint('generator_port')
    endpoint = urlsplit(PLC_MULTICAST)
    if (endpoint.scheme == 'tcp' and (not endpoint.hostname
            or not endpoint.port or endpoint.path)):
        raise ValueError('Expected a TCP host and port for plc_multicast.')
    if (not PLC_MULTICAST or not GENERATOR_IP_ADDRESS
            or not GENERATOR_PORT or not 0 < GENERATOR_PORT <= 65535):
        raise ValueError('Incomplete hardware configuration in config.ini.')
