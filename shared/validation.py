"""Numerical feedback shared by the waveform interfaces."""

from math import isfinite
import tkinter as tk

from constants import ConstantsShared


FIRST, LAST = ConstantsShared.TIME_INTERVAL
TIME_MESSAGE = f'Keep times within [{FIRST}, {LAST}] ms.'


def watch(entry, validate):
    """Check edits after Tk updates the input, rounding only on focus loss."""
    variable = entry.cget('textvariable')
    if not variable:
        entry.value = tk.StringVar(entry, value = entry.get())
        entry.configure(textvariable = entry.value)
    else:
        entry.value = tk.StringVar(entry, name = str(variable))

    def changed(*args):
        if not entry.pending:
            entry.pending = entry.after_idle(check)

    def check():
        entry.pending = None
        validate(editing = True)

    def cancel(event):
        if entry.pending:
            entry.after_cancel(entry.pending)
        entry.value.trace_remove('write', trace)

    entry.pending = None
    entry.bind('<Destroy>', cancel, add = '+')
    trace = entry.value.trace_add('write', changed)
    entry.bind('<FocusOut>', validate)


class Validation:
    """Collect errors for one pass over a group of numerical entries."""
    def __init__(self, event = None, editing = False):
        self.editing = editing
        self.focused_out = event.widget if event else None
        self.errors = []
        self.complete = True

    def reject(self, message, *entries):
        """Flag every affected field and show each distinct message once."""
        for entry in entries:
            entry.configure(style = 'Invalid.TEntry')
        if message not in self.errors:
            self.errors.append(message)

    def number(self, entry, digits, limits = None, message = None):
        """
        Validate a finite value and round it on focus loss or submission.

        Args
        ----
        entry (FloatValidatedEntry):
            Input being checked.
        digits (int):
            Number of decimal places retained.
        limits (tuple):
            Optional inclusive bounds in the displayed units.
        message (str):
            Feedback for values outside those bounds.
        """
        entry.configure(style = 'Valid.TEntry')
        text = entry.get()
        try:
            value = float(text)
            if not isfinite(value):
                raise ValueError
        except ValueError:
            self.complete = False
            if text or (not self.editing and self.focused_out is None):
                self.reject('Fill all entries with finite numbers.', entry)
            return None

        if limits and not limits[0] <= value <= limits[1]:
            self.reject(message, entry)
            return None

        value = round(value, digits) or 0.
        if (not self.editing and self.focused_out in (None, entry)
                and float(text) != value):
            entry.replace_value(value)
        return value

    def time(self, entry):
        """Validate a time against the PPS window in ms."""
        return self.number(
                entry, ConstantsShared.TIME_DECIMALS,
                ConstantsShared.TIME_INTERVAL, TIME_MESSAGE
        )

    def show(self, notice, button = None):
        """Display accumulated feedback and report whether work may proceed."""
        notice.configure(text = '\n'.join(self.errors))
        valid = self.complete and not self.errors
        if button is not None:
            button.configure(state = 'normal' if valid else 'disabled')
        return valid


# End
