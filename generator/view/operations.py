"""Dialogs for editing candidate waveforms and template oscillations."""

from decimal import Decimal
import tkinter as tk

from generator.view import widgets
from shared import cosmetics
from shared.dialogs import grab_when_visible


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
        self.notice = cosmetics.Label(
                panel, text = '', style = 'Secondary.Danger.TLabel',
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
        cosmetics.Button(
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
        entry.bind('<FocusOut>', self.validate_fields)
        return entry

    def validate_fields(self, event = None):
        """Show validation errors inline without applying any edits."""
        try:
            values = self.values()
        except ValueError:
            self.notice.configure(text = 'Fill all entries with numbers.')
            return
        try:
            self.apply(values, preview = True)
        except ValueError as error:
            self.notice.configure(text = str(error))
            return
        self.notice.configure(text = '')
        return values

    def done(self):
        """Apply the validated settings and dismiss the dialog."""
        values = self.validate_fields()
        if values is not None:
            self.apply(values)
            self.destroy()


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

    def update_units(self, event):
        """Scale factors are dimensionless."""
        offset = self.operation.get() in ('Add', 'Subtract')
        self.units.configure(text = 'kA from' if offset else 'from')

    def values(self):
        """Return the selected operation and numerical operands."""
        return (
                self.operation.get(), self.field.get().removesuffix(' primary'),
                float(self.amount.get()), float(self.start.get()),
                float(self.stop.get())
        )


class OscillationDialog(OperationDialog):
    """Edit the two modulation profiles for one template."""
    def __init__(self, root, mode, settings, apply):
        """
        Args
        ----
        mode (str):
            Template defining the BT amplitude scale.
        settings (dict):
            Current BT and BP oscillation settings.
        apply (callable):
            Validate the profiles and optionally store them on the template.
        """
        super().__init__(root, f'{mode} oscillations', apply)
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

    def change_shape(self, event = None):
        """Show a phase or delay row only when a channel uses it."""
        for profile in self.profiles.values():
            profile.change_shape()
        for key in ('phase', 'delay'):
            if any(p.hidden != key for p in self.profiles.values()):
                self.labels[key].grid()
            else:
                self.labels[key].grid_remove()

    def values(self):
        """Return independent settings for both channels."""
        return {key: profile.values() for key, profile in self.profiles.items()}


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
            entry.bind('<FocusOut>', panel.winfo_toplevel().validate_fields)
            self.entries[key] = entry

    def change_shape(self):
        """Preserve both entries while displaying the applicable one."""
        self.hidden = 'delay' if self.shape.get() == 'Sine' else 'phase'
        for key in ('delay', 'phase'):
            if key == self.hidden:
                self.entries[key].grid_remove()
            else:
                self.entries[key].grid()

    def values(self):
        """Read only the controls applicable to the selected shape."""
        values = dict(self.settings, shape = self.shape.get())
        for key, entry in self.entries.items():
            if key != self.hidden:
                value = float(entry.get())
                if self.percent and key in ('initial', 'final'):
                    value = float(Decimal(str(value)) / 100)
                values[key] = value
        return values


# End
