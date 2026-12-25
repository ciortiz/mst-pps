"""Numerical validation of waveform points and template parameters."""

import numpy as np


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


### Entry validation ###


def syntax_validator(proposal):
    """
    Validate an entry value against supported syntax.

    Args
    ----
    proposal (str):
        Value populating the entry during when this function is called.

    Returns
    -------
    bool:
        `True` if syntax is valid, otherwise `False`.
    """
    return proposal not in ['', '-', '.', '-.']


def limits_validator(proposal, converter, lower_bound, upper_bound):
    """
    Validate an entry value against numerical bounds.

    Args
    ----
    proposal (float):
        Value populating the entry during when this function is called.
    converter (callable):
        Callable expression that converts the entry value into the standard
        units of the signal generator (ms for time values and primary-kA
        for currents).
    lower_bound (float):
        Lower limit for the entry value.
    upper_bound (float):
        Upper limit for the entry value.

    Returns
    -------
    bool:
        `False` if any limits are exceeded, otherwise `True`.
    """
    if callable(converter):
        try:
            proposal = converter()
        except Exception:
            return False

    return lower_bound <= proposal <= upper_bound


# End
