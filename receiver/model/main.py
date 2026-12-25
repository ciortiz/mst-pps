"""
Main model -- initialises data and logic handlers for the receiver.
"""

import fcntl
import logging
from pathlib import Path

import numpy as np

from constants import ConstantsShared
from receiver.model.commit import CommitModel
from receiver.model.plot import PlotModel
from receiver.model.shots import ShotModel
from receiver.model.status import StatusModel
from shared.utils import StateVariables


class Model:
    """Canonical model for the receiver application."""
    def __init__(
            self,
            subscriber,
            common_file=ConstantsShared.COMMON_FILE
    ):
        """
        Initialise models and track changes to the common file.

        Args
        ----
        subscriber (shared.labview_listener.LabVIEWSubscriber):
            Instance of the subscriber to the PLC-LabVIEW multicast.
        common_file (str):
            File shared between the signal generator and receiver, which
            contains the user-generated candidate waveforms.
        """
        self.model_status = StatusModel(subscriber)
        self.model_plot = PlotModel()
        self.model_commit = CommitModel()
        self.model_shots = ShotModel()

        self.common_filepath = Path(common_file)
        self.last_modified = self.common_filepath.stat().st_mtime_ns

    def reset_generator(self):
        """Discard pending demand only after a successful manual reset."""
        self.model_commit.program(True)
        self.last_modified = self.common_filepath.stat().st_mtime_ns
        self.model_commit.candidate_state = StateVariables()

    def _download_waveforms(self):
        """
        Download waveform data from the common file.

        Notes
        -----
        Data in the common file are expected to be formatted as:

            BT (ms), BT (primary kA), BP (ms), BP (primary kA)
            -14.0, 0.0, -14.0, 0.0
            ..., ..., ..., ...
            106.0, 0.0, 106.0, 0.0

            So, four columns of data are expected, and the first row
            contains non-numeric data and so should be ignored (it exists
            for labeling purposes). These observations define the download
            procedure as conducted herein.
        The `fcntl` module is used to prevent race conditions in accessing
            the common file at the same time as the signal generator. This
            module is only available on Unix-based OS, and so a different
            approach would be needed to run these programs on Windows OS.
        """
        try:
            with self.common_filepath.open('r') as f:
                fcntl.flock(f.fileno(), fcntl.LOCK_SH | fcntl.LOCK_NB)

                dataset = np.loadtxt(f, delimiter = ',', skiprows = 1)
        except BlockingIOError:
            # File is being written to; let the caller handle the exception
            raise
        except Exception:
            logging.critical(
                    'Failed to download waveforms from'
                    f' "{self.common_filepath}".'
            )
            raise
        finally:
            try:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
            except Exception:
                # Harmless skip if the file was never opened
                pass

        if dataset.shape[1] != 4:
            logging.critical(
                    'Unexpected number of data columns encountered when'
                    ' attempting to download waveforms from'
                    f' "{self.common_filepath}". Download failed.'
            )
            raise RuntimeError
        bt_array = dataset[:, :2]
        bp_array = dataset[:, 2:]

        # Remove any `nan` rows, if necessary
        valid_bt_rows = ~np.isnan(bt_array[:, 0])
        valid_bp_rows = ~np.isnan(bp_array[:, 0])
        bt_array = bt_array[valid_bt_rows]
        bp_array = bp_array[valid_bp_rows]

        self.model_commit.candidate_state.bt_wave = bt_array
        self.model_commit.candidate_state.bp_wave = bp_array

    def has_new_data(self):
        """
        Determine whether new data have been written to the common file
        and, if so, download them.

        Returns
        -------
        bool:
            `True` if new data exist and `False` if otherwise.
        """
        timestamp = self.common_filepath.stat().st_mtime_ns
        if timestamp != self.last_modified:
            try:
                self._download_waveforms()
            except BlockingIOError:
                # Another process is blocking access; try again later
                return False
            else:
                self.last_modified = timestamp
                return True
        return False


# End
