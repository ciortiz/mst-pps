"""Notebook entries with consistent dimensions and numerical precision."""

from constants import ConstantsGenerator as PPS
from shared.widgets import FloatValidatedEntry


class ValidatedEntry(FloatValidatedEntry):
    """Bind keyboard filtering to the notebook's numerical fields."""
    width = 8
    digits = PPS.CURRENT_DECIMALS

    def __init__(self, master, **kwargs):
        super().__init__(master, width = self.width, **kwargs)


class ValidatedTimeEntry(ValidatedEntry):
    """Time in ms on the PPS grid."""
    width = 5
    digits = PPS.TIME_DECIMALS


class ValidatedBTEntry(ValidatedEntry):
    """BT current, field or reversal parameter."""


class ValidatedBPEntry(ValidatedEntry):
    """BP primary or plasma current."""


# End
