"""Read and write four-column waveform files."""

import fcntl

import numpy as np

from constants import ConstantsShared


def save_common(state):
    """Lock the common file before truncating it and writing candidates."""
    with open(ConstantsShared.COMMON_FILE, 'a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.truncate(0)
        save_waveforms(f, state)
        f.flush()


def save_waveforms(file, state):
    """
    Pad the shorter waveform with NaNs to preserve independent times.

    Args
    ----
    file (str or file object):
        Local CSV path or the open common file.
    state (shared.utils.StateVariables):
        BT and BP primary-current waveforms in ms and kA.
    """
    BT_arr, BP_arr = state.bt_wave, state.bp_wave

    length_BT = BT_arr.shape[0]
    length_BP = BP_arr.shape[0]
    max_length = max(length_BT, length_BP)
    if length_BT < max_length:
        BT_arr = np.pad(
                BT_arr,
                ((0, max_length - length_BT), (0, 0)),
                mode = 'constant',
                constant_values = np.nan
        )
    if length_BP < max_length:
        BP_arr = np.pad(
                BP_arr,
                ((0, max_length - length_BP), (0, 0)),
                mode = 'constant',
                constant_values = np.nan
        )

    header = 'BT (ms), BT (primary kA), BP (ms), BP (primary kA)'
    dataset = np.column_stack((
            BT_arr[:, 0], BT_arr[:, 1], BP_arr[:, 0], BP_arr[:, 1]
    ))
    np.savetxt(file, dataset, delimiter = ',', header = header, comments = '')


def load_waveforms(file):
    """Return the two waveform arrays without padding."""
    dataset = np.loadtxt(file, delimiter = ',', skiprows = 1, ndmin = 2)
    if dataset.shape[1] != 4:
        raise ValueError('Expected four columns of waveform data.')
    return (
            dataset[~np.isnan(dataset[:, 0]), :2],
            dataset[~np.isnan(dataset[:, 2]), 2:]
    )


# End
