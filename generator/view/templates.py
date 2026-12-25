"""
Herein we define operations for developing primary-current waveforms that
are characteristic of reversed-field pinches and tokamaks, for use with the
PPS signal generator.
"""

import tkinter as tk

from generator.model.templates import TemplateModel
from generator.view import widgets
from shared import cosmetics


class TemplateWaveformsPage:
    """Template page for the waveforms cookbook."""
    def __init__(self, view, master):
        """
        Initialise the interface for a template waveforms cookbook.

        Args
        ----
        view (generator.view.main.View):
            Instance of the signal generator interface.
        master (tkinter.Widget):
            Parent widget.
        """
        self.view = view
        self.constants = view.constants
        self.entry_list = []
        self.var_plasma_current = None  # override in subclasses
        self.var_toroidal_field = None  # override in subclasses

        self.init_high_level_interface(master)

    def init_high_level_interface(self, master):
        """
        Initialise containers and high-level widgets for the page.

        Args
        ----
        master (tkinter.Widget):
            Parent widget of the interface.
        """
        # Frames
        self.frame_entries = cosmetics.Frame(
                master, style = 'Secondary.TFrame',
                row = 1, column = 0, pady = 1, sticky = 'n'
        )
        self.frame_notice = cosmetics.Frame(
                master, style = 'Secondary.TFrame',
                row = 2, column = 0, pady = 1, sticky = 'n'
        )
        self.frame_buttons = cosmetics.Frame(
                master, style = 'Secondary.TFrame',
                row = 3, column = 0, pady = 1, sticky = 'n'
        )

        self.frame_basic = cosmetics.Frame(
                self.frame_entries, style = 'Secondary.TFrame',
                row = 0, column = 0, padx = 5, pady = (6, 3), sticky = 'ew'
        )
        heading = cosmetics.Frame(
                self.frame_entries, style = 'Secondary.TFrame',
                row = 1, column = 0, padx = 10, sticky = 'ew'
        )
        for column in (0, 2):
            heading.grid_columnconfigure(column, weight = 1)
            cosmetics.Frame(
                    heading, height = 1, style = 'Advanced.TFrame',
                    row = 0, column = column, sticky = 'ew'
            )
        cosmetics.Label(
                heading, text = 'Advanced',
                style = 'Secondary.Important.TLabel',
                row = 0, column = 1, padx = 8
        )
        self.frame_advanced = cosmetics.Frame(
                self.frame_entries, style = 'Secondary.TFrame',
                row = 2, column = 0, padx = 5, pady = (3, 0), sticky = 'ew'
        )

        # Labels
        self.label_notice = cosmetics.Label(
                self.frame_notice,
                text = '',
                style = 'Secondary.Danger.TLabel',
                row = 0, column = 0, sticky = 'we'
        )

        # Buttons
        self.button_previous = cosmetics.Button(
                self.frame_buttons,
                text = 'Previous',
                style = 'Template.Solid.Secondary.TButton',
                row = 0, column = 0, padx = 13, pady = (0, 5)
        )
        self.button_clear = cosmetics.Button(
                self.frame_buttons,
                text = 'Clear changes',
                style = 'Template.Solid.Secondary.TButton',
                row = 0, column = 1, padx = 13, pady = (0, 5)
        )
        self.button_preview = cosmetics.Button(
                self.frame_buttons,
                text = 'Preview',
                style = 'Template.Solid.Primary.TButton',
                row = 0, column = 2, padx = 13, pady = (0, 5)
        )

    def init_oscillations(self, mode, row):
        """Place the oscillation toggle and settings link below the controls."""
        self.mode = mode
        panel = cosmetics.Frame(
                self.frame_advanced, style = 'Secondary.TFrame',
                row = row, column = 0, columnspan = 2, sticky = 'w'
        )
        self.checkbutton_oscillations = cosmetics.Checkbutton(
                panel, styler = self.view.cosmetics, state = 0,
                text = 'Superimpose oscillations',
                row = 0, column = 0, padx = 3, pady = 5
        )
        self.settings_link = cosmetics.Label(
                panel, text = '(settings)', style = 'Secondary.TLabel',
                foreground = self.view.cosmetics.colors['primary'],
                cursor = 'hand2', underline = 1, takefocus = True,
                row = 0, column = 1, padx = 6
        )

    def _custom_entry(
            self,
            entry_widget,
            master,
            textvariable,
            row,
            column,
            converter = None,
            is_absolute = False,
            padx = (3, 5),
            pady = 5,
            sticky = None
    ):
        """
        Custom short-hand for waveforms-cookbook entries.

        Args
        ----
        entry_widget (widgets.ValidatedEntry):
            Validated entry widget.
        master (tkinter.Widget):
            Parent widget for the entry.
        textvariable (tkinter.DoubleVar):
            Variable associated with the contents of the entry.
        row (int):
            Row placement within the master's grid.
        column (int):
            Column placement within the master's grid.
        converter (callable):
            Callable expression that converts the entry value into standard
            signal-generator units.
        is_absolute (bool):
            Flag identifying the entry value as an expected absolute value
            (`True`) or not (`False`).
        padx (int or tuple):
            External horizontal padding on the entry.
        pady (int or tuple):
            External vertical padding on the entry.
        sticky (str or int):
            Specifies to what edges of its cell the entry sticks.

        Returns
        -------
        entry_widget (ttk.Entry):
            Reference to the entry widget.
        """
        entry_widget = entry_widget(
                master,
                constants = self.constants,
                bound_list = self.entry_list,
                bound_label = self.label_notice,
                bound_button = self.button_preview,
                converter=converter,
                is_absolute=is_absolute,
                textvariable=textvariable,
                row=row, column=column, padx=padx, pady=pady, sticky=sticky
        )
        return entry_widget

    def _custom_label(
            self,
            master,
            text,
            row,
            column,
            padx = (5, 3),
            pady = 5,
            sticky = None
    ):
        """
        Custom short-hand for waveforms-cookbook labels.

        Args
        ----
        master (tkinter.Widget):
            Parent widget for the label.
        text (str):
            Content of the label.
        row (int):
            Row placement within the master's grid.
        column (int):
            Column placement within the master's grid.
        padx (int or tuple):
            External horizontal padding on the label.
        pady (int or tuple):
            External vertical padding on the label.
        sticky (str or int):
            Specifies to what edges of its cell the label sticks.

        Returns
        -------
        label_widget (ttk.Label):
            Reference to the label widget.
        """
        label_widget = cosmetics.Label(
                master=master,
                text=text,
                style = 'Secondary.TLabel',
                width = 25,
                row=row, column=column, padx=padx, pady=pady, sticky=sticky
        )
        return label_widget

    def separator(self, master, row):
        """Separate field settings with a single border-colored line."""
        cosmetics.Frame(
                master, height = 1, style = 'Rule.TFrame',
                row = row, column = 0, columnspan = 2, padx = 5, pady = 2,
                sticky = 'ew'
        )

    def rampdown_interval(self, row, start, stop):
        """
        Place the paired start and stop entries on a single row.

        Args
        ----
        row (int):
            Grid row in the basic settings frame.
        start, stop (tkinter.DoubleVar):
            Start and end times for the ramp-down interval in ms.
        """
        self._custom_label(
                self.frame_basic, text = 'Ramp-down interval (ms):',
                row = row, column = 0
        )
        interval = cosmetics.Frame(
                self.frame_basic, style = 'Secondary.TFrame',
                row = row, column = 1, padx = (3, 5), pady = 5
        )
        cosmetics.Label(
                interval, text = 'to', style = 'Secondary.TLabel',
                row = 0, column = 1, padx = 2
        )
        for column, variable in ((0, start), (2, stop)):
            entry = self._custom_entry(
                    widgets.ValidatedTimeEntry, interval, variable,
                    row = 0, column = column, padx = 2, pady = 0
            )
            self.entry_list.append(entry)

    def bias_amplitude(self):
        """Place the BP bias amplitude below the plasma current."""
        self._custom_label(
                self.frame_basic, text = 'BP-bias amplitude (kA):',
                row = 1, column = 0
        )
        self.var_bias_amplitude = tk.DoubleVar()
        self.entry_bias_amplitude = self._custom_entry(
                widgets.ValidatedBPEntry, self.frame_basic,
                self.var_bias_amplitude, row = 1, column = 1, is_absolute = True
        )
        self.entry_list.append(self.entry_bias_amplitude)

    def IP_to_IPpri(self):
        """Convert the plasma-current entry for limits validation."""
        return TemplateModel({
                'var_plasma_current': self.var_plasma_current.get()
        }).IP_to_IPpri()

    def BTW_to_ITpri(self):
        """Convert the toroidal-field entry for limits validation."""
        return TemplateModel({
                'var_toroidal_field': self.var_toroidal_field.get()
        }).BTW_to_ITpri()


# End
