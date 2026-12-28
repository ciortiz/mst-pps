"""Numerical validation of waveform points and template parameters."""

import numpy as np

from constants import ConstantsGenerator as PPS
from generator.model.templates import TemplateModel


def order_validator(array):
    """
    Validate whether an array is ordered by its first-column values.

    Args
    ----
    array (array-like):
        Array being validated.

    Returns
    -------
    bool:
        `True` if the array's first-column values are ordered, otherwise
        `False`.
    """
    return np.all(array[:, 0][:-1] < array[:, 0][1:])


def full_order_validator(array_1, array_2):
    """
    Conduct order validation on two arrays (in practice, the BT and BP
    arrays).

    Args
    ----
    array_1 (array-like):
        First of two arrays on which order validation is being conducted.
    array_2 (array-like):
        Second of two arrays on which order validation is being conducted.

    Returns
    -------
    bool:
        `True` if both arrays are ordered, otherwise `False`.
    """
    return order_validator(array_1) and order_validator(array_2)


def BT_limits_validator(array, constants):
    """
    Validate a BT array's elements against numerical bounds.

    Args
    ----
    array (numpy.ndarray):
        Array whose elements are being compared against BT limits.
    constants (constants.ConstantsGenerator):
        Global constants for the generator.

    Returns
    -------
    bool:
        `False` if any elements exceed BT limits, otherwise `True`.
    """
    min_time, max_time = constants.TIME_INTERVAL
    lower_BT, upper_BT = constants.BT_LIMITS
    time_column = array[:, 0]
    current_column = array[:, 1]

    return np.all(
            (current_column >= lower_BT) & (current_column <= upper_BT) &
            (time_column >= min_time) & (time_column <= max_time)
    )


def BP_limits_validator(array, constants):
    """
    Validate a BP array's elements against numerical bounds.

    Args
    ----
    array (numpy.ndarray):
        Array whose elements are being compared against BP limits.
    constants (constants.ConstantsGenerator):
        Global constants for the generator.

    Returns
    -------
    bool:
        `False` if any elements exceed BP limits, otherwise `True`.
    """
    min_time, max_time = constants.TIME_INTERVAL
    lower_BP, upper_BP = constants.BP_LIMITS
    time_column = array[:, 0]
    current_column = array[:, 1]

    return np.all(
            (current_column >= lower_BP) & (current_column <= upper_BP) &
            (time_column >= min_time) & (time_column <= max_time)
    )


def full_limits_validator(BT_array, BP_array, constants):
    """
    Validate both BT and BP arrays against numerical bounds.

    Args
    ----
    BT_array (array-like):
        Array denoting BT values.
    BP_array (array-like):
        Array denoting BP values.
    constants (constants.ConstantsGenerator):
        Global constants for the generator.

    Returns
    -------
    bool:
        `True` if both are within limits, otherwise `False`.
    """
    BT_valid = BT_limits_validator(BT_array, constants)
    BP_valid = BP_limits_validator(BP_array, constants)

    return BT_valid and BP_valid


def template_errors(values):
    """
    Yield actionable messages and the names of the affected controls.

    Args
    ----
    values (dict):
        Rounded template inputs. Missing numerical values are None.
    """
    fields = {
            key[4:]: value for key, value in values.items()
            if key.startswith('var_')
    }

    def issue(message, *names):
        return message, tuple('var_' + name for name in names)

    ip_max = PPS.BP_MAX_PRIMARY * PPS.IPPRI_TO_IP
    bt_max = PPS.BT_MAX_PRIMARY * PPS.ITPRI_TO_BTW
    scale = 10 ** PPS.CURRENT_DECIMALS
    bt_max = np.floor(bt_max * scale) / scale
    limits = {
            'plasma_current': ('plasma current', -ip_max, ip_max, 'kA'),
            'toroidal_field': ('toroidal field', -bt_max, bt_max, 'G'),
            'bias_amplitude': ('BP bias', 0, PPS.BP_MAX_PRIMARY, 'kA'),
            'corecock_amplitude': (
                    'core-cocking amplitude', 0, PPS.BT_MAX_PRIMARY, 'kA'
            )
    }
    first, last = PPS.TIME_INTERVAL
    for key, value in fields.items():
        if key == 'F_ramp_start' and not values['checkbutton_F_ramp']:
            continue
        if key == 'BT_flattop_start':
            F = fields['reversal_parameter']
            if F == 0 or (F and F > 0 and not values['checkbutton_F_ramp']):
                continue
        if value is None or key == 'reversal_parameter':
            continue
        if key in limits:
            label, low, high, unit = limits[key]
            if not low <= value <= high:
                yield issue(
                        f'Keep {label} within [{low}, {high}] {unit}.', key
                )
        elif not first <= value <= last:
            yield issue(f'Keep times within [{first}, {last}] ms.', key)

    rfp = 'reversal_parameter' in fields
    start = 'flattop_end' if rfp else 'BP_flattop_end'
    stop = 'waveform_end' if rfp else 'BP_waveform_end'
    a, b = fields[start], fields[stop]
    if a is not None and a <= TemplateModel.BP_FLATTOP_START:
        yield issue('Start ramp-down after 0.6 ms.', start)
    if b == last:
        yield issue(f'End ramp-down before {last} ms.', stop)
    if None not in (a, b) and a >= b:
        yield issue('Start ramp-down before it ends.', start, stop)

    if not rfp:
        end = fields['corecock_end']
        latest = last - TemplateModel.CORECOCK_RAMP_DOWN
        if end is not None and end > latest:
            yield issue(f'Stop core-cocking by {latest} ms.', 'corecock_end')
        if None not in (b, end):
            earliest = round(
                    b + TemplateModel.CORECOCK_DELAY, PPS.TIME_DECIMALS
            )
            if end <= earliest:
                yield issue(
                        f'Stop core-cocking after it starts at {earliest} ms.',
                        stop, 'corecock_end'
                )
        return

    ip, bt = fields['plasma_current'], fields['toroidal_field']
    F = fields['reversal_parameter']
    if F is None:
        return
    if None not in (ip, bt):
        low, high = TemplateModel.F_limits(ip, bt)
        if not low <= F <= high:
            message = f'Keep F within [{low}, {high}] for these settings.'
            if not np.isfinite(low):
                message = 'Keep F below 1.'
            yield issue(message, 'reversal_parameter')

    ramp = values['checkbutton_F_ramp']
    reversal = fields['reversal_time']
    if F > 0 and not ramp:
        if bt == 0:
            yield issue(
                    'Use a nonzero toroidal field for positive F.',
                    'toroidal_field'
            )
        elif (None not in (ip, bt, reversal, a) and F < 1 and
                abs(ip) <= ip_max and abs(bt) <= bt_max):
            try:
                time = TemplateModel(values).positive_unramped_F_start_time()
            except ValueError as error:
                yield issue(str(error), 'reversal_time')
            else:
                if time != TemplateModel.BIAS_END and not 1 < time < a:
                    yield issue(
                            f'BT reaches F at {time} ms. Adjust reversal so '
                            'this falls after 1 ms and before ramp-down.',
                            'reversal_time', start
                    )
        return

    if reversal is not None and reversal <= TemplateModel.RFP_BT_INITIAL_END:
        yield issue('Set reversal after 1 ms.', 'reversal_time')
    if F == 0:
        if None not in (reversal, b) and reversal >= b:
            yield issue(
                    'Set reversal before ramp-down ends.', 'reversal_time', stop
            )
        return

    sequence = ['reversal_time']
    if ramp:
        sequence.append('F_ramp_start')
    sequence.extend(['BT_flattop_start', start])
    labels = {
            'reversal_time': 'reversal', 'F_ramp_start': 'the F ramp',
            'BT_flattop_start': 'BT flat-top', start: 'ramp-down'
    }
    for left, right in zip(sequence, sequence[1:]):
        t1, t2 = fields[left], fields[right]
        if None not in (t1, t2) and t1 >= t2:
            yield issue(
                    f'Set {labels[left]} before {labels[right]}.', left, right
            )


# End
