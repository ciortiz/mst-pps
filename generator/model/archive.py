"""Load selected archived primary demands from the MST tree."""

from datetime import date

import numpy as np

from constants import ConstantsGenerator as PPS
from .operations import TIMES
from .validators import BP_limits_validator, BT_limits_validator
from shared import config


def shot_date(number):
    """Decode an MST shot number with a year offset from 1900."""
    text = str(number)
    if (len(text) != 10 or not text.isascii() or not text.isdecimal()
            or text[0] == '0' or text[-3:] == '000'):
        raise ValueError('Enter a ten-digit MST shot number.')
    try:
        day = date(1900 + int(text[:3]), int(text[3:5]), int(text[5:7]))
    except ValueError as error:
        raise ValueError('Check the date in the shot number.') from error
    if day > date.today():
        raise ValueError('Choose a shot from today or earlier.')
    return day


def waveform(seconds, amperes):
    """Check the complete 10 kHz archive grid and convert to ms and kA."""
    times = np.asarray(seconds, dtype = float) * 1e3
    current = np.asarray(amperes, dtype = float) / 1e3
    grid = TIMES[:-1]
    if (times.shape != grid.shape or current.shape != grid.shape
            or not np.allclose(times, grid, atol = .00001, rtol = 0)
            or not np.all(np.isfinite(current))):
        raise ValueError('Expected the full 10 kHz demand in seconds and A.')
    return np.column_stack((grid, current))


def load_shot(number, channel = 'Both'):
    """Read today's shot locally or an earlier shot on the archive server."""
    local = shot_date(number) == date.today()
    if config.TEST_MODE:
        raise RuntimeError('MDSplus is unavailable in test mode.')
    if not local and not config.ARCHIVE_SERVER:
        raise ValueError('Set archive_server under [mdsplus] in config.ini.')

    import MDSplus as mds

    shot = int(number)
    paths = {
            'Both': (PPS.BT_NODE, PPS.BP_NODE),
            'BT': (PPS.BT_NODE,),
            'BP': (PPS.BP_NODE,)
    }[channel]
    waves = []
    if local:
        tree = mds.Tree(PPS.TREE_NAME, shot, 'READONLY')
        try:
            for path in paths:
                signal = tree.getNode(path).getData()
                waves.append(waveform(
                        signal.getDimensionAt(0).data(), signal.data()
                ))
        finally:
            tree.close()
    else:
        connection = mds.Connection(config.ARCHIVE_SERVER)
        try:
            connection.openTree(PPS.TREE_NAME, shot)
            try:
                for path in paths:
                    waves.append(waveform(
                            connection.get(f'DIM_OF({path})').data(),
                            connection.get(path).data()
                    ))
            finally:
                connection.closeTree(PPS.TREE_NAME, shot)
        finally:
            disconnect = getattr(connection, 'disconnect', None)
            if disconnect:
                disconnect()
    for path, wave in zip(paths, waves):
        validate = (BT_limits_validator if path == PPS.BT_NODE
                else BP_limits_validator)
        if not validate(wave, PPS):
            raise ValueError(f'Archived demand exceeds PPS limits at {path}.')
    return waves


# End
