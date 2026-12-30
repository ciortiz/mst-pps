"""Match confirmed PPS demands to completed MST shots."""

from collections import deque
from copy import deepcopy
import logging
import time

import numpy as np

from constants import ConstantsReceiver, ConstantsShared
from shared.config import TEST_MODE


class ShotModel:
    """Track one charging interval and its delayed shot-number check."""
    def __init__(self):
        self.charging_shot = None
        self.pending = None
        self.recorded = set()
        self.confirmed = deque()

    def observe(self, sample, committed_state):
        """
        Return the new shot number and frozen demand once the delay expires.

        Args
        ----
        sample (tuple or None):
            Shot, state and monotonic reception time from a valid broadcast.
        committed_state (shared.utils.StateVariables or None):
            Last confirmed demand, or None during an uncertain upload.
        """
        self.track_charge(sample, committed_state)
        if self.confirmed:
            deadline, shot, demand = self.confirmed[0]
            now = sample[2] if sample else time.monotonic()
            if now >= deadline:
                self.confirmed.popleft()
                return shot, demand

    def track_charge(self, sample, committed_state):
        """Only unconfirmed shots depend on continued listener coverage."""
        if sample is None:
            self.charging_shot = self.pending = None
            return

        number, state, received = sample
        digits = str(number).strip()
        if (not digits.isascii() or not digits.isdecimal() or int(digits) <= 0
                or not state or state in ('--', 'PDC')):
            self.charging_shot = self.pending = None
            return

        shot = int(digits)
        if state.startswith('CHARGING'):
            # A second charge before the check makes attribution ambiguous.
            self.pending = None
            if self.charging_shot is None:
                self.charging_shot = shot
            return

        if self.charging_shot is not None:
            previous = self.charging_shot
            self.charging_shot = None
            if committed_state is None:
                logging.warning('Unconfirmed PPS demand. Skipping archive.')
                return
            self.pending = (
                    previous, received + ConstantsReceiver.SHOT_DELAY,
                    deepcopy(committed_state)
            )

        if self.pending is not None:
            previous, deadline, demand = self.pending
            if shot != previous or received >= deadline:
                self.pending = None
                if shot != previous and shot not in self.recorded:
                    self.recorded.add(shot)
                    self.confirmed.append((deadline, shot, demand))


def write_shot(shot, demand):
    """
    Write interpolated BT and BP demand in A on the PPS time grid in s.

    Args
    ----
    shot (int):
        New MST shot number confirmed after charging ended.
    demand (shared.utils.StateVariables):
        Frozen primary-current waveforms in ms and kA.
    """
    if TEST_MODE:
        return

    import MDSplus as mds

    times = np.arange(
            *ConstantsShared.TIME_INTERVAL, ConstantsShared.SAMPLING_PERIOD
    )
    dimension = mds.Float64Array(times / 1e3)
    dimension.setUnits('s')
    tree = mds.Tree(ConstantsReceiver.TREE_NAME, shot, 'NORMAL')
    try:
        channels = (
                (ConstantsReceiver.BT_NODE, demand.bt_wave),
                (ConstantsReceiver.BP_NODE, demand.bp_wave)
        )
        nodes = [(path, tree.getNode(path), wave) for path, wave in channels]
        for path, node, wave in nodes:
            current = np.interp(times, wave[:, 0], wave[:, 1])
            values = mds.Float64Array(current * 1e3)
            values.setUnits('A')
            try:
                node.putData(mds.Signal(values, None, dimension))
            except Exception as error:
                raise RuntimeError(
                        f'{path} ({type(error).__name__}): {error}'
                ) from error
    finally:
        tree.close()
    logging.info('Saved PPS demand for MST shot %s.', shot)


# End
