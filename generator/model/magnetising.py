"""Read the local Rogowski signal and adjust BP demand on the PPS grid."""

import numpy as np

from constants import ConstantsGenerator as PPS
from generator.model.operations import replace_interval, TIMES
from shared.config import TEST_MODE


def read_current(shot):
    """Return the local shot's time in ms and calibrated current in kA."""
    if TEST_MODE:
        raise RuntimeError('MDSplus is unavailable in test mode.')

    import MDSplus as mds

    tree = mds.Tree(PPS.TREE_NAME, shot, 'READONLY')
    try:
        signal = tree.getNode(PPS.MAGNETISING_NODE).getData()
        seconds = np.array(signal.getDimensionAt(0).data(), dtype = float)
        raw = np.array(signal.data(), dtype = float)
    finally:
        tree.close()
    return seconds * 1e3, raw * PPS.MAGNETISING_SCALE


def adjust_bp(wave, interval, times, current):
    """
    Add calibrated magnetising current during the programmed flat-top.

    Args
    ----
    wave (numpy.ndarray):
        Committed BP demand in ms and primary kA.
    interval (tuple):
        Plasma flat-top start and end in ms, inclusive.
    times, current (numpy.ndarray):
        Measured times in ms and calibrated primary current in kA.
    """
    start, stop = interval
    grid = TIMES[(TIMES >= start) & (TIMES <= stop)]
    if (times.ndim != 1 or times.shape != current.shape or times.size < 2
            or not np.all(np.isfinite(times)) or not np.all(np.diff(times) > 0)
            or not np.all(np.isfinite(current))):
        raise ValueError('Invalid magnetising-current signal.')
    if (grid.size < 2 or times[0] > start + 1e-6 or times[-1] < stop - 1e-6
            or start < wave[0, 0] or stop > wave[-1, 0]):
        raise ValueError('Data do not cover the plasma flat-top.')

    demand = np.interp(grid, *wave.T)
    addition = np.interp(grid, times, current)
    adjusted = demand + np.where(demand != 0, addition, 0.)
    clipped = np.clip(adjusted, *PPS.BP_LIMITS)
    result = replace_interval(wave, 'BP', grid, clipped)
    digits = PPS.CURRENT_DECIMALS
    changed = np.any(np.round(clipped, digits) != np.round(demand, digits))
    return result if changed else wave, bool(np.any(adjusted != clipped))


# End
