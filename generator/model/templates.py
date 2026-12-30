"""Model for RFP and tokamak waveform generation."""

import json
from pathlib import Path
import pickle

import numpy as np

from constants import ConstantsGenerator, MU_0


class TemplateModel:
    """Compute template waveforms from a snapshot of the input parameters."""
    # Fixed template times and durations, in ms.
    MINOR_RADIUS = 0.52  # m
    BIAS_START = -13.9
    BIAS_END = 0.5
    BP_FLATTOP_START = 0.6
    RFP_BT_RAMP_START = -3.
    RFP_BT_INITIAL_START = -1.3
    RFP_BT_INITIAL_END = 3.
    TOKAMAK_BT_RAMP_START = -7.
    TOKAMAK_BT_FLATTOP_START = -1.
    CORECOCK_AMPLITUDE = 24.  # primary kA
    CORECOCK_END = 100.
    CORECOCK_DELAY = 5.
    CORECOCK_RAMP_DOWN = 4.

    def __init__(self, values):
        """
        Args
        ----
        values (dict):
            Template entry values and checkbutton states keyed by the
            corresponding attribute names on the template page.
        """
        self.values = values
        self.constants = ConstantsGenerator

    def IP_to_IPpri(self):
        """
        Convert plasma current to primary-kA units.

        Returns
        -------
        IPpri (float):
            Primary poloidal current corresponding to the plasma current.
        """
        IP = self.values['var_plasma_current']  # kA
        conversion_factor = self.constants.IPPRI_TO_IP

        IPpri = IP / conversion_factor  # kA
        IPpri = np.round(IPpri, self.constants.CURRENT_DECIMALS)

        return IPpri

    def BTW_to_ITpri(self):
        """
        Convert toroidal field to primary-kA units.

        Returns
        -------
        ITpri (float):
            Primary toroidal current corresponding to the edge toroidal
            field.
        """
        BTW = self.values['var_toroidal_field']  # G
        conversion_factor = self.constants.ITPRI_TO_BTW  # G / kA

        ITpri = BTW / conversion_factor  # kA
        ITpri = np.round(ITpri, self.constants.CURRENT_DECIMALS)

        return ITpri

    def _insert_to_array(self, array, row, value):
        """
        Insert an array element into an already-populated array.

        Args
        ----
        array (array-like):
            Array in which the passed value is being inserted.
        row (int):
            Row in which to insert the array value.
        value (numpy.ndarray):
            Array element to insert into the populated array.
        """
        new_arr = np.zeros((array.shape[0] + 1, array.shape[1]))
        new_arr[:row] = array[:row]
        new_arr[row] = value
        new_arr[row + 1 :] = array[row:]
        return new_arr

    @classmethod
    def F_limits(cls, plasma_current, toroidal_field):
        """
        Invert the reversal parameter conversion at the BT current limit.

        Args
        ----
        plasma_current (float):
            Requested plasma current in kA.
        toroidal_field (float):
            Initial field in G. Only its sign enters the conversion.
        """
        if not plasma_current or not toroidal_field:
            return -np.inf, 1 - 10 ** -ConstantsGenerator.CURRENT_DECIMALS
        BPW = MU_0 * abs(plasma_current) / (2 * np.pi * cls.MINOR_RADIUS)
        limit = (
                ConstantsGenerator.BT_MAX_PRIMARY
                * ConstantsGenerator.ITPRI_TO_BTW
        )
        # Solve F**2 <= 2 * ratio**2 * (1 - F) without cancellation.
        ratio = limit / BPW
        root = np.hypot(ratio, np.sqrt(2))
        lower = -ratio * (ratio + root)
        upper = 2 * ratio / (ratio + root)
        scale = 10 ** ConstantsGenerator.CURRENT_DECIMALS
        return (
                np.ceil(lower * scale) / scale,
                min(np.floor(upper * scale), scale - 1) / scale
        )

    def F_to_ITpri(self):
        """
        Convert reversal parameter to primary-kA units.

        The reversal parameter is given by
            F = BT(a) / <BT>.
        Rearranging this gives the edge toroidal field as a function of
        the reversal parameter, the latter which is prescribed by the user.
        The average toroidal field can be approximated by the pinch
        parameter,
            theta = BP(a) / <BT> = mu_0 * IP / (2 * pi * a * <BT>),
        which itself can be related to F via the Polynomial Function Model
        (PFM) as
            F approx. 1 - theta ** 2 / 2,
        hence
            BT(a) = mu_0 * IP * F / (2 * pi * a * (2 - 2F) ** (1/2)),
        from which the primary toroidal current can be obtained by Ampere's
        law.

        Returns
        -------
        ITpri (float):
            Primary toroidal current corresponding to the input reversal
            parameter.
        """
        F = self.values['var_reversal_parameter']
        magnetic_permeability = MU_0
        minor_radius = self.MINOR_RADIUS
        IP = self.values['var_plasma_current']  # kA
        BT = self.values['var_toroidal_field']  # G
        if not np.isfinite(F) or F >= 1:
            raise ValueError('Keep F below 1.')
        theta = np.sqrt(2 - 2 * F)
        conversion_factor = self.constants.ITPRI_TO_BTW  # G / kA

        BPW = magnetic_permeability * abs(IP) / (2 * np.pi * minor_radius)
        BTW = np.sign(BT) * F * BPW / theta
        ITpri = BTW / conversion_factor  # kA
        ITpri = np.round(ITpri, self.constants.CURRENT_DECIMALS)

        return ITpri

    def positive_unramped_F_start_time(self):
        """
        Compute the time value at which an un-ramped, positive-F toroidal
        field ramps to its F-value.

        Returns
        -------
        intermediate_time (float):
            Time at which the F-value is reached in the un-ramped,
            positive-F case.
        """
        reversal_time = self.values['var_reversal_time']
        end_bias_time = self.BIAS_END
        F_as_ITpri = self.F_to_ITpri()
        BT_as_ITpri = self.BTW_to_ITpri()

        # Use ramp rate defined by the reversal time for any case
        if not BT_as_ITpri or end_bias_time == reversal_time:
            raise ValueError(
                    'For positive F without Ramp F, use a nonzero toroidal '
                    'field and a reversal time after the initial flat-top.'
            )
        ramp_rate = BT_as_ITpri / (end_bias_time - reversal_time)

        if F_as_ITpri < BT_as_ITpri:
            intermediate_time = reversal_time - (F_as_ITpri / ramp_rate)
        elif F_as_ITpri == BT_as_ITpri:
            intermediate_time = end_bias_time
        else:
            shift = (F_as_ITpri - BT_as_ITpri) / (-ramp_rate)
            intermediate_time = end_bias_time + shift

        intermediate_time = np.round(
                intermediate_time, self.constants.TIME_DECIMALS
        )

        return intermediate_time

    def RFP_arrays(self):
        """
        Create RFP-waveform arrays.

        Returns
        -------
        BT_arr (numpy.ndarray):
            BT waveform array.
        BP_arr (numpy.ndarray):
            BP waveform array.
        """
        min_time, max_time = self.constants.TIME_INTERVAL

        ITpri = self.BTW_to_ITpri()
        F = self.values['var_reversal_parameter']
        F_as_ITpri = self.F_to_ITpri()
        BT_arr = np.zeros((6, 2))
        BT_arr[0] = np.array([min_time, 0.])
        BT_arr[1] = np.array([self.RFP_BT_RAMP_START, 0.])
        BT_arr[2] = np.array([self.RFP_BT_INITIAL_START, ITpri])
        BT_arr[3] = np.array([self.RFP_BT_INITIAL_END, ITpri])
        BT_arr[4] = np.array([self.values['var_waveform_end'], 0.])
        BT_arr[5] = np.array([max_time, 0.])
        if F > 0 and not self.values['checkbutton_F_ramp']:
            BT_arr = self._insert_to_array(
                    BT_arr,
                    row = 4,
                    value = np.array([
                            self.values['var_flattop_end'], F_as_ITpri
                    ])
            )

            intermediate_time = self.positive_unramped_F_start_time()
            if intermediate_time != self.BIAS_END:
                BT_arr = self._insert_to_array(
                        BT_arr,
                        row = 4,
                        value = np.array([
                                intermediate_time, F_as_ITpri
                        ])
                )
        elif F == 0:
            BT_arr = self._insert_to_array(
                    BT_arr,
                    row = 4,
                    value = np.array([
                            self.values['var_reversal_time'], 0.
                    ])
            )
        else:
            BT_arr = self._insert_to_array(
                    BT_arr,
                    row = 4,
                    value = np.array([
                            self.values['var_flattop_end'], F_as_ITpri
                    ])
            )
            BT_arr = self._insert_to_array(
                    BT_arr,
                    row = 4,
                    value = np.array([
                            self.values['var_BT_flattop_start'], F_as_ITpri
                    ])
            )
            BT_arr = self._insert_to_array(
                    BT_arr,
                    row = 4,
                    value = np.array([
                            self.values['var_reversal_time'], 0.
                    ])
            )
            if self.values['checkbutton_F_ramp']:
                BT_arr = self._insert_to_array(
                        BT_arr,
                        row = 5,
                        value = np.array([
                                self.values['var_F_ramp_start'], 0.
                        ])
                )

        BP_arr = self.BP_array(
                self.values['var_flattop_end'], self.values['var_waveform_end']
        )
        return BT_arr, BP_arr

    def BP_array(self, ramp_start, ramp_end):
        """
        Generate the BP bias, flat-top and plasma-current ramp-down.

        Args
        ----
        ramp_start, ramp_end (float):
            Times in ms at which BP leaves flat-top and reaches zero.
        """
        min_time, max_time = self.constants.TIME_INTERVAL
        IPpri = self.IP_to_IPpri()
        bias = -np.sign(IPpri) * self.values['var_bias_amplitude']
        return np.array([
                [min_time, 0.],
                [self.BIAS_START, bias],
                [self.BIAS_END, bias],
                [self.BP_FLATTOP_START, IPpri],
                [ramp_start, IPpri],
                [ramp_end, 0.],
                [max_time, 0.]
        ])

    def tokamak_arrays(self):
        """
        Generate tokamak waveforms with BT held until BP reaches zero.

        The core-cocking plateau starts five milliseconds later. Its end
        is selected by the operator, leaving four milliseconds to reach
        zero BT demand before the end of the operating window.
        """
        min_time, max_time = self.constants.TIME_INTERVAL
        BP_end = self.values['var_BP_waveform_end']
        precision = self.constants.TIME_DECIMALS
        core_start = np.round(BP_end + self.CORECOCK_DELAY, precision)
        core_stop = self.CORECOCK_END
        BT_end = np.round(core_stop + self.CORECOCK_RAMP_DOWN, precision)
        if BT_end > max_time:
            latest = max_time - self.CORECOCK_RAMP_DOWN
            raise ValueError(
                    f'Stop core-cocking by {latest:.1f} ms '
                    'to allow BT to reach zero.'
            )
        if core_start >= core_stop:
            raise ValueError(
                    f'Core-cocking starts at {core_start:.1f} ms. '
                    'Choose an earlier BP ramp-down.'
            )

        ITpri = self.BTW_to_ITpri()
        core_swing = -np.sign(ITpri) * self.CORECOCK_AMPLITUDE
        BT_points = [
                [min_time, 0.],
                [self.TOKAMAK_BT_RAMP_START, 0.],
                [self.TOKAMAK_BT_FLATTOP_START, ITpri],
                [BP_end, ITpri],
                [core_start, core_swing],
                [core_stop, core_swing],
                [BT_end, 0.]
        ]
        if BT_end < max_time:
            BT_points.append([max_time, 0.])

        BP_arr = self.BP_array(self.values['var_BP_flattop_end'], BP_end)
        return np.array(BT_points), BP_arr

    @staticmethod
    def reversal_time(IP, BT0):
        """
        Apply the 2007 empirical fit to MST parameters.

        Args
        ----
        IP (float):
            Magnitude of the plasma current in kA.
        BT0 (float):
            Magnitude of the initial toroidal field in G.

        Returns
        -------
        float:
            Reversal time in ms.
        """
        if IP == 0.:
            IP = 1.  # avoid division by zero

        # Empirical fit
        legacy_reversal_time = 1e3 * 0.8 * (
                - 1.020e-6 * BT0
                - 2.367e-8 * BT0 ** 2
                + 2.613e-3 * BT0 / IP
                + 1.542e-5 * BT0 ** 2 / IP
                + 1.923e-1 * BT0 / IP ** 2
                - 3.758e-4 * BT0 ** 2 / IP ** 2
        )  # ms
        # Ensure reversal time is bound reasonably
        earliest = TemplateModel.RFP_BT_INITIAL_END + 0.1
        legacy_reversal_time = max(earliest, min(legacy_reversal_time, 12.))
        legacy_reversal_time = np.round(
                legacy_reversal_time, ConstantsGenerator.TIME_DECIMALS
        )
        return legacy_reversal_time


def save_parameters(directory, history):
    """Replace the two most recent successful previews together."""
    path = Path(directory) / 'previews.json'
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(history, allow_nan = False))
    temporary.replace(path)


class LegacyParameter(pickle.Unpickler):
    """Read only simple data from old, per-entry pickle files."""
    def find_class(self, module, name):
        """Prevent loading Python classes or functions on startup."""
        raise pickle.UnpicklingError('Expected a numerical template entry.')


def load_parameters(directory, names):
    """Read preview history, falling back to trusted legacy settings."""
    path = Path(directory) / 'previews.json'
    if path.exists():
        history = json.loads(path.read_text())
        if not isinstance(history, list) or len(history) > 2:
            raise ValueError('Invalid preview history.')
        for snapshot in history:
            if not (isinstance(snapshot, dict) and 'enabled' in snapshot
                    and isinstance(snapshot.get('values'), dict)
                    and set(names) <= snapshot['values'].keys()):
                raise ValueError('Incomplete preview settings.')
        return history
    values = {}
    try:
        for name in names:
            with (Path(directory) / f'{name}.pkl').open('rb') as f:
                values[name] = LegacyParameter(f).load()
    except FileNotFoundError:
        return []
    except (EOFError, pickle.UnpicklingError) as error:
        raise ValueError('Cannot read old preview settings.') from error
    return [dict(values = values, enabled = False)]


# End
