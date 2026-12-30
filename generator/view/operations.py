"""Dialogs for editing candidate waveforms and template oscillations."""

from decimal import Decimal
import tkinter as tk

from constants import ConstantsGenerator as PPS
from ..model.archive import shot_date
from ..model.operations import (
        NYQUIST, oscillation_start, OscillationErrors
)
from . import widgets
from shared import cosmetics
from shared.dialogs import grab_when_visible
from shared.validation import Validation, watch


class OperationDialog(tk.Toplevel):
    """Keep edits local until the controller accepts the entire operation."""
    def __init__(self, root, title, apply):
        """
        Args
        ----
        root (tkinter.Tk):
            Parent application window.
        title (str):
            Dialog title.
        apply (callable):
            Check inputs with preview = True or accept them on Done.
        """
        super().__init__(root)
        self.title(title)
        self.transient(root)
        self.resizable(False, False)
        self.apply = apply
        panel = cosmetics.Frame(
                self, style = 'Secondary.TFrame',
                row = 0, column = 0, padx = 10, pady = 10
        )
        self.fields = cosmetics.Frame(
                panel, style = 'Secondary.TFrame',
                row = 0, column = 0, padx = 5, pady = (10, 2)
        )
        self.notice = cosmetics.Notice(
                panel, text = '', style = 'Secondary.Danger.TLabel',
                wraplength = 400, justify = 'center',
                row = 1, column = 0, padx = 10
        )
        buttons = cosmetics.Frame(
                panel, style = 'Secondary.TFrame', row = 2, column = 0
        )
        cosmetics.Button(
                buttons, text = 'Cancel', command = self.destroy,
                style = 'Outlined.Danger.TButton',
                row = 0, column = 0, padx = 36, pady = 8
        )
        self.button_done = cosmetics.Button(
                buttons, text = 'Done', command = self.done,
                style = 'Solid.Primary.TButton',
                row = 0, column = 1, padx = 36, pady = 8
        )
        self.bind('<Return>', lambda event: self.done())
        self.bind('<Escape>', lambda event: self.destroy())
        grab_when_visible(self)

    def label(self, text, row, column):
        """Place a field label in the dialog."""
        return cosmetics.Label(
                self.fields, text = text, style = 'Secondary.TLabel',
                row = row, column = column, padx = 4, pady = 4
        )

    def choice(self, choices, value, column):
        """Place a read-only selector on the first row."""
        box = cosmetics.Combobox(
                self.fields, values = choices, state = 'readonly',
                style = 'ReadOnly.TCombobox', width = 10,
                row = 0, column = column, padx = 4, pady = 4
        )
        box.set(value)
        return box

    def entry(self, value, row, column, width):
        """Place an editable number in the dialog."""
        entry = cosmetics.FloatValidatedEntry(
                self.fields, width = width, row = row, column = column,
                padx = 4, pady = 4
        )
        entry.insert(0, str(value))
        watch(entry, self.validate_fields)
        return entry

    def validate_fields(self, event = None, editing = False):
        """Show validation errors inline without applying any edits."""
        check = Validation(event, editing)
        values = self.values(check)
        if check.complete and not check.errors:
            try:
                self.apply(values, preview = True)
            except ValueError as error:
                self.show_error(check, error)
        if check.show(self.notice, self.button_done):
            return values

    def done(self):
        """Apply the validated settings and dismiss the dialog."""
        values = self.validate_fields()
        if values is not None:
            self.apply(values)
            self.destroy()


class ShotDialog(OperationDialog):
    """Request an MST shot number and allow cancellation during the read."""
    def __init__(self, root, apply):
        super().__init__(root, 'Load MDSplus demand', apply)
        self.label('MST shot:', 0, 0)
        self.number = self.entry('', 0, 1, 12)
        self.number.configure(
                validatecommand = (self.register(self.valid_number), '%P')
        )
        self.label('Load:', 0, 2)
        self.channel = self.choice(('Both', 'BT', 'BP'), 'Both', 3)
        self.number.focus_set()
        self.loading = False
        self.validate_fields(editing = True)

    @staticmethod
    def valid_number(text):
        """Allow deletion or up to ten digits forming a positive integer."""
        return not text or (
                len(text) <= 10 and text.isascii() and text.isdecimal()
                and text[0] != '0'
        )

    def validate_fields(self, event = None, editing = False):
        if self.loading:
            return
        check = Validation(event, editing)
        text = self.number.get()
        self.number.configure(style = 'Valid.TEntry')
        try:
            shot_date(text)
        except ValueError as error:
            if editing and len(text) < 10:
                check.complete = False
            else:
                check.reject(str(error), self.number)
        if check.show(self.notice, self.button_done):
            return int(text)

    def done(self):
        number = self.validate_fields()
        if number is not None:
            self.loading = True
            self.button_done.configure(state = 'disabled', text = 'Loading...')
            self.number.configure(state = 'disabled')
            self.channel.configure(state = 'disabled')
            self.apply(number, self.channel.get())

    def failed(self, error):
        """Keep the shot available for a retry."""
        self.loading = False
        self.number.configure(state = 'normal')
        self.channel.configure(state = 'readonly')
        self.button_done.configure(state = 'normal', text = 'Done')
        self.notice.configure(text = f'{type(error).__name__}: {error}')


class ArithmeticDialog(OperationDialog):
    """Choose one field, an arithmetic operation and an inclusive interval."""
    def __init__(self, root, apply):
        super().__init__(root, 'Arithmetic', apply)
        operations = ('Add', 'Subtract', 'Multiply', 'Divide')
        self.operation = self.choice(operations, 'Add', 0)
        fields = ('BT primary', 'BP primary')
        self.field = self.choice(fields, fields[0], 1)
        self.label('by', 0, 2)
        self.amount = self.entry('', 0, 3, widgets.ValidatedBTEntry.width)
        self.units = self.label('kA from', 0, 4)
        self.start = self.entry('', 0, 5, widgets.ValidatedTimeEntry.width)
        self.label('ms to', 0, 6)
        self.stop = self.entry('', 0, 7, widgets.ValidatedTimeEntry.width)
        self.label('ms', 0, 8)
        self.operation.bind('<<ComboboxSelected>>', self.update_units)
        self.field.bind('<<ComboboxSelected>>', self.validate_fields)
        self.validate_fields(editing = True)

    def update_units(self, event):
        """Scale factors are dimensionless."""
        offset = self.operation.get() in ('Add', 'Subtract')
        self.units.configure(text = 'kA from' if offset else 'from')
        self.validate_fields(event)

    def values(self, check):
        """Round times and operands in the same units as the editor."""
        operation = self.operation.get()
        field = self.field.get().removesuffix(' primary')
        amount = check.number(self.amount, PPS.CURRENT_DECIMALS)
        if operation == 'Divide' and amount == 0:
            check.compare('Cannot divide by zero.', self.amount)
        start = check.time(self.start)
        stop = check.time(self.stop)
        return operation, field, amount, start, stop

    def show_error(self, check, error):
        """Identify an operand that would exceed the selected field limit."""
        check.reject(str(error), self.amount)


class OscillationDialog(OperationDialog):
    """Edit the two modulation profiles for one template."""
    def __init__(self, root, mode, settings, apply, ramp_down):
        """
        Args
        ----
        mode (str):
            Template defining the BT amplitude scale.
        settings (dict):
            Current BT and BP oscillation settings.
        apply (callable):
            Validate the profiles and optionally store them on the template.
        ramp_down (float):
            BP ramp-down time in ms or None for an incomplete template.
        """
        super().__init__(root, f'{mode} oscillations', apply)
        self.ramp_down = ramp_down
        self.profiles = {}
        bt_title = 'BT (x F)' if mode == 'RFP' else 'BT (% flat-top)'
        self.labels = {}
        self.label('Shape:', 1, 0).grid_configure(sticky = 'w')
        for row, (key, text) in enumerate(Profile.fields, 2):
            self.labels[key] = self.label(f'{text}:', row, 0)
            self.labels[key].grid_configure(sticky = 'w')

        for column, field in enumerate(('BT', 'BP'), 1):
            title = bt_title if field == 'BT' else 'BP (plasma kA)'
            cosmetics.Label(
                    self.fields, text = title,
                    style = 'Secondary.Important.TLabel',
                    row = 0, column = column, padx = 10, pady = 5
            )
            profile = Profile(
                    self.fields, column, settings[field],
                    percent = field == 'BT' and mode == 'Tokamak'
            )
            self.profiles[field] = profile
            profile.shape.bind('<<ComboboxSelected>>', self.change_shape)
        self.change_shape()
        self.validate_fields(editing = True)

    def change_shape(self, event = None):
        """Show a phase or delay row only when a channel uses it."""
        for profile in self.profiles.values():
            profile.change_shape()
        for key in ('phase', 'delay'):
            if any(p.hidden != key for p in self.profiles.values()):
                self.labels[key].grid()
            else:
                self.labels[key].grid_remove()

        if event:
            self.validate_fields(event)

    def values(self, check):
        """Return independent settings for both channels."""
        values = {}
        for field, profile in self.profiles.items():
            settings = profile.values(check)
            values[field] = settings
            if self.ramp_down is None or settings['start'] is None:
                continue
            entries = [profile.entries['start']]
            if settings['shape'] == 'Triangle':
                if settings['delay'] is None:
                    continue
                entries.append(profile.entries['delay'])
            try:
                oscillation_start(field, settings, self.ramp_down)
            except ValueError as error:
                check.compare(str(error), *entries)
        return values

    def show_error(self, check, error):
        """Identify each channel exceeding the combined current limit."""
        if not isinstance(error, OscillationErrors):
            check.reject(str(error))
            return
        for field, message in error.errors.items():
            entries = self.profiles[field].entries
            check.reject(message, entries['initial'], entries['final'])


class Profile:
    """Wave shape and linear amplitude and frequency ramps for one field."""
    fields = (
            ('start', 'Start (ms)'), ('initial', 'Start amplitude'),
            ('final', 'End amplitude'), ('low', 'Start frequency (Hz)'),
            ('high', 'End frequency (Hz)'), ('phase', 'Phase (x pi)'),
            ('delay', 'Delay (ms)')
    )

    def __init__(self, panel, column, settings, percent):
        """
        Args
        ----
        panel (tkinter.Widget):
            Container for the channel controls.
        column (int):
            Channel column in the shared settings grid.
        settings (dict):
            Initial entries for this channel.
        percent (bool):
            Display stored amplitude fractions as percentages.
        """
        self.settings = settings
        self.percent = percent
        self.shape = cosmetics.Combobox(
                panel, values = ('Sine', 'Triangle'), width = 10,
                state = 'readonly', style = 'ReadOnly.TCombobox',
                row = 1, column = column, padx = 10, pady = 4
        )
        self.shape.set(settings['shape'])
        self.entries = {}
        for row, (key, _) in enumerate(self.fields, 2):
            width = widgets.ValidatedBTEntry.width
            if key in ('start', 'delay'):
                width = widgets.ValidatedTimeEntry.width
            entry = cosmetics.FloatValidatedEntry(
                    panel, width = width, row = row, column = column,
                    padx = 5, pady = 4
            )
            value = settings[key]
            if percent and key in ('initial', 'final'):
                value = float(Decimal(str(value)) * 100)
            entry.insert(0, str(value))
            watch(entry, panel.winfo_toplevel().validate_fields)
            self.entries[key] = entry

    def change_shape(self):
        """Preserve both entries while displaying the applicable one."""
        self.hidden = 'delay' if self.shape.get() == 'Sine' else 'phase'
        for key in ('delay', 'phase'):
            if key == self.hidden:
                self.entries[key].grid_remove()
            else:
                self.entries[key].grid()

    def values(self, check = None):
        """Use the visible units when rounding and validating each entry."""
        if check is None:
            check = Validation()
        values = dict(self.settings, shape = self.shape.get())
        for key, entry in self.entries.items():
            if key == self.hidden:
                continue
            if key == 'start':
                value = check.time(entry)
            elif key == 'delay':
                span = PPS.TIME_INTERVAL[1] - PPS.TIME_INTERVAL[0]
                value = check.number(
                        entry, PPS.TIME_DECIMALS, (0, span),
                        f'Keep delay within [0, {span}] ms.'
                )
            elif key in ('low', 'high'):
                value = check.number(
                        entry, 2, (0, NYQUIST),
                        f'Keep frequencies within [0, {NYQUIST}] Hz.'
                )
            elif key == 'phase':
                value = check.number(
                        entry, 5, (-2, 2), 'Keep phase within [-2, 2] x pi.'
                )
            else:
                value = check.number(
                        entry, PPS.CURRENT_DECIMALS, (0, float('inf')),
                        'Use nonnegative amplitudes.'
                )
                if self.percent and value is not None:
                    value = float(Decimal(str(value)) / 100)
            values[key] = value
        return values


# End
