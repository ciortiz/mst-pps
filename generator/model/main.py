"""Main model -- initialises data and logic handlers for the generator."""

from copy import deepcopy
from pathlib import Path

import numpy as np

from constants import ConstantsGenerator
from generator.model.files import save_common
from shared.utils import StateVariables


class Model:
    """Canonical model for the generator application."""
    def __init__(self, subscriber):
        """
        Initialise the waveform states and local storage.

        Args
        ----
        subscriber (shared.labview_listener.LabVIEWSubscriber):
            Instance of the subscriber to the PLC-LabVIEW multicast.
        """
        self.subscriber = subscriber
        self.commit_is_needed = False
        self.zero_state = StateVariables()
        self.temp_state = StateVariables()
        self.commit_state = StateVariables()
        self.revert_state = StateVariables()

        for directory in (
                ConstantsGenerator.SAVE_DIR,
                ConstantsGenerator.RFP_PREV_DIR,
                ConstantsGenerator.TOKAMAK_PREV_DIR
        ):
            Path(directory).mkdir(parents = True, exist_ok = True)

    def commit_candidates(self):
        """Advance the committed and previous states after publication."""
        candidates = deepcopy(self.temp_state)
        save_common(candidates)
        self.revert_state = self.commit_state
        self.commit_state = candidates

    def array_to_str(self, array):
        """
        Convert an array into a two-column string with a comma delimiter.

        Args
        ----
        array (array-like):
            Array being converted into a string.

        Returns
        -------
        str:
            String reflection of the array.
        """
        return '\n'.join(', '.join(map(str, row)) for row in array)

    def str_to_array(self, input_str):
        """
        Convert an input string into a 2-D array of floats.

        Args
        ----
        input_str (str):
            String content being converted into an array.

        Returns
        -------
        array (bool or numpy.ndarray):
            Array representation of the input string.
        """
        filter_rows = [
                row.split(',') for row in
                input_str.replace(' ', '').splitlines()
        ]
        try:
            arr = np.array(filter_rows, dtype = float)
            return arr if arr.ndim == 2 and arr.shape[1] == 2 else False
        except ValueError:
            return False

# End
