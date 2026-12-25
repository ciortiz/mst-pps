"""View for the RFP template controls."""

import tkinter as tk

import numpy as np

from generator.model.templates import TemplateModel
from generator.view import validators, widgets
from generator.view.templates import TemplateWaveformsPage
from shared import cosmetics


class RFP(TemplateWaveformsPage):
    """RFP waveform generator."""

    parameters = (
            'var_plasma_current',
            'var_toroidal_field',
            'var_reversal_parameter',
            'var_reversal_time',
            'var_BT_flattop_start',
            'var_flattop_end',
            'var_waveform_end',
            'var_bias_amplitude',
            'var_F_ramp_start',
            'checkbutton_reversal_time',
            'checkbutton_F_ramp',
    )

    ### Interface initialisation ###

    def __init__(self, view, master):
        """
        Initialise the interface for generating RFP plasma waveforms.

        Args
        ----
        view (generator.view.main.View):
            Instance of the signal generator interface.
        master (tkinter.Widget):
            Parent widget.
        """
        super().__init__(view, master)
        self.prev_dir = self.constants.RFP_PREV_DIR
        self.legacy_reversal_time = None

        self.init_defaults()
        self.init_basic_controls()
        self.init_advanced_controls()

        self.init_oscillations('RFP', 1)
        self.set_to_default()

    def init_defaults(self):
        """Initialise default parameters."""
        # Basic parameters
        self.DEFAULT_PLASMA_CURRENT = 200.  # kA
        self.DEFAULT_TOROIDAL_FIELD = 280.  # G
        self.DEFAULT_REVERSAL_PARAMETER = -0.15
        self.DEFAULT_REVERSAL_TIME_CHECK = 1
        self.DEFAULT_BT_FLATTOP_START = 12.  # ms
        self.DEFAULT_FLATTOP_END = 40.  # ms
        self.DEFAULT_WAVEFORM_END = 50.  # ms

        # Advanced parameters
        self.DEFAULT_BIAS_AMPLITUDE = 1.  # kA
        self.DEFAULT_F_RAMP_CHECK = 0
        self.DEFAULT_F_RAMP_START = 5.  # ms

    def init_basic_controls(self):
        """Initialise the basic controls interface."""
        # Plasma current
        self.label_plasma_current = self._custom_label(
                self.frame_basic,
                text = 'Plasma current (kA):',
                row = 0, column = 0
        )
        self.var_plasma_current = tk.DoubleVar()
        self.entry_plasma_current = self._custom_entry(
                widgets.ValidatedBPEntry,
                master = self.frame_basic,
                converter = self.IP_to_IPpri,
                textvariable = self.var_plasma_current,
                row = 0, column = 1
        )
        self.entry_plasma_current.bind(
                '<KeyRelease>', self.compute_legacy_reversal_time
        )
        self.entry_list.append(self.entry_plasma_current)
        self.bias_amplitude()
        self.var_flattop_end = tk.DoubleVar()
        self.var_waveform_end = tk.DoubleVar()
        self.rampdown_interval(2, self.var_flattop_end, self.var_waveform_end)

        self.separator(self.frame_basic, 3)

        # Toroidal field
        self.label_toroidal_field = self._custom_label(
                self.frame_basic,
                text = 'Initial BT (G):',
                row = 4, column = 0
        )
        self.var_toroidal_field = tk.DoubleVar()
        self.entry_toroidal_field = self._custom_entry(
                widgets.ValidatedBTEntry,
                master = self.frame_basic,
                converter = self.BTW_to_ITpri,
                textvariable = self.var_toroidal_field,
                row = 4, column = 1
        )
        self.entry_toroidal_field.bind(
                '<KeyRelease>', self.compute_legacy_reversal_time
        )
        self.entry_list.append(self.entry_toroidal_field)

        # Reversal parameter
        self.label_reversal_parameter = self._custom_label(
                self.frame_basic,
                text = 'Reversal (F) parameter:',
                row = 5, column = 0
        )
        self.var_reversal_parameter = tk.DoubleVar()
        self.entry_reversal_parameter = self._custom_entry(
                widgets.ValidatedBTEntry,
                master = self.frame_basic,
                converter = self.F_to_ITpri,
                textvariable = self.var_reversal_parameter,
                row = 5, column = 1
        )
        self.entry_reversal_parameter.bind(
                '<KeyRelease>', self.F_configures_interface
        )
        self.entry_list.append(self.entry_reversal_parameter)

        # Reversal time
        self.frame_reversal_time = cosmetics.Frame(
                self.frame_basic, style = 'Secondary.TFrame',
                row = 6, column = 0, padx = (5, 3), pady = 5, sticky = 'w'
        )
        self.label_reversal_time = self._custom_label(
                self.frame_reversal_time,
                text = 'Reversal time (ms):',
                row = 0, column = 0, padx = 0, pady = 2
        )
        self.var_legacy_reversal_time = tk.StringVar()
        self.checkbutton_reversal_time = cosmetics.Checkbutton(
                self.frame_reversal_time,
                styler = self.view.cosmetics,
                text = self.var_legacy_reversal_time,
                state = 1,
                command = self.check_reversal_time,
                row = 1, column = 0, padx = 0, pady = 2, sticky = 'w'
        )

        self.var_reversal_time = tk.DoubleVar()
        self.entry_reversal_time = self._custom_entry(
                widgets.ValidatedTimeEntry,
                master = self.frame_basic,
                textvariable = self.var_reversal_time,
                row = 6, column = 1
        )
        self.entry_reversal_time.bind(
                '<KeyRelease>', self.on_manual_reversal_time
        )
        self.entry_list.append(self.entry_reversal_time)

        # BT flat-top start
        self.label_BT_flattop_start = self._custom_label(
                self.frame_basic,
                text = 'Start BT flat-top (ms):',
                row = 7, column = 0
        )
        self.var_BT_flattop_start = tk.DoubleVar()
        self.entry_BT_flattop_start = self._custom_entry(
                widgets.ValidatedTimeEntry,
                master = self.frame_basic,
                textvariable = self.var_BT_flattop_start,
                row = 7, column = 1
        )
        self.entry_list.append(self.entry_BT_flattop_start)

    def init_advanced_controls(self):
        """Initialise the optional F ramp."""

        # Reversal ramp
        self.frame_F_ramp = cosmetics.Frame(
                self.frame_advanced, style = 'Secondary.TFrame',
                row = 0, column = 0, columnspan = 2, sticky = 'we'
        )

        self.checkbutton_F_ramp = cosmetics.Checkbutton(
                self.frame_F_ramp,
                styler = self.view.cosmetics,
                text = 'Ramp F',
                state = 0,
                command = self.check_F_ramp,
                row = 0, column = 0, padx = (3, 0), pady = 5
        )

        self.frame_F_ramp_time = cosmetics.Frame(
                self.frame_F_ramp, style = 'Secondary.TFrame',
                row = 0, column = 1, padx = (0, 3), pady = 5
        )
        self.label_F_ramp_prefix = cosmetics.Label(
                self.frame_F_ramp_time,
                text = '(ramp at',
                style = 'Secondary.TLabel',
                row = 0, column = 0, padx = 2, sticky = 'w'
        )
        self.var_F_ramp_start = tk.DoubleVar()
        self.entry_F_ramp_start = self._custom_entry(
                widgets.ValidatedTimeEntry,
                master = self.frame_F_ramp_time,
                textvariable = self.var_F_ramp_start,
                row = 0, column = 1, padx = 2, pady = 0, sticky = 'w'
        )
        self.entry_list.append(self.entry_F_ramp_start)
        self.label_F_ramp_suffix = cosmetics.Label(
                self.frame_F_ramp_time,
                text = 'ms)',
                style = 'Secondary.TLabel',
                row = 0, column = 2, padx = 2, sticky = 'w'
        )

    ### Interface-relevant methods ###

    def compute_legacy_reversal_time(self, event = None):
        """
        Compute the reversal time as in legacy operation.

        The reversal time is computed using an empirical fit to MST
        parameters from 2007 created by Dr K McCollam.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        try:
            IP = self.var_plasma_current.get()
            BT0 = self.var_toroidal_field.get()
            IP = abs(IP)
            BT0 = abs(BT0)
        except (tk.TclError, ValueError):
            IP = 1.
            BT0 = 0.
        legacy_reversal_time = TemplateModel.reversal_time(IP, BT0)

        self.legacy_reversal_time = legacy_reversal_time  # record result
        self.var_legacy_reversal_time.set(
                f'Use legacy ({legacy_reversal_time} ms)'
        )
        if self.checkbutton_reversal_time.state:
            self.var_reversal_time.set(legacy_reversal_time)

    def F_to_ITpri(self):
        """Convert the reversal parameter for limits validation."""
        return TemplateModel({
                'var_reversal_parameter': self.var_reversal_parameter.get(),
                'var_plasma_current': self.var_plasma_current.get(),
                'var_toroidal_field': self.var_toroidal_field.get()
        }).F_to_ITpri()

    def F_configures_interface(self, event = None):
        """
        Configure the interface relevant to reversal based on the value
        of the reversal parameter.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        try:
            F = self.var_reversal_parameter.get()
        except tk.TclError:
            return

        checkbutton_state = self.checkbutton_F_ramp.state
        original_label = 'Reversal time (ms):'
        special_label = 'Virtual reversal time (ms):'

        label = original_label if F < 0 else special_label
        if F < 0 or (F > 0 and checkbutton_state):
            start_state = 'normal'
        else:
            start_state = 'disabled'

        if self.entry_BT_flattop_start['state'] != start_state:
            self.entry_BT_flattop_start['state'] = start_state
        if self.label_reversal_time['text'] != label:
            self.label_reversal_time['text'] = label

    def check_reversal_time(self):
        """Configure the reversal-time entry value on a check toggle."""
        if self.checkbutton_reversal_time.state:
            self.var_reversal_time.set(self.legacy_reversal_time)

    def on_manual_reversal_time(self, event = None):
        """
        Uncheck the reversal-time checkbutton on a manual adjustment.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        is_checked = self.checkbutton_reversal_time.state
        try:
            reversal_time = self.var_reversal_time.get()
            entry_value = np.round(
                    reversal_time, self.constants.TIME_DECIMALS
            )
            mismatch = entry_value != self.legacy_reversal_time
        except (tk.TclError, ValueError):
            mismatch = True

        if is_checked and mismatch:
            self.checkbutton_reversal_time.state = 0

    def check_F_ramp(self):
        """Configure the interface on a check toggle."""
        if self.checkbutton_F_ramp.state:
            state = 'normal'
        else:
            state = 'disabled'

        self.entry_F_ramp_start['state'] = state
        self.F_configures_interface()

    def set_to_default(self):
        """Reset entries to default values."""
        # Basic parameters
        self.var_plasma_current.set(self.DEFAULT_PLASMA_CURRENT)
        self.var_toroidal_field.set(self.DEFAULT_TOROIDAL_FIELD)
        self.compute_legacy_reversal_time()
        self.var_reversal_parameter.set(self.DEFAULT_REVERSAL_PARAMETER)
        self.var_BT_flattop_start.set(self.DEFAULT_BT_FLATTOP_START)
        self.var_flattop_end.set(self.DEFAULT_FLATTOP_END)
        self.var_waveform_end.set(self.DEFAULT_WAVEFORM_END)

        # Advanced parameters
        self.var_bias_amplitude.set(self.DEFAULT_BIAS_AMPLITUDE)
        self.var_F_ramp_start.set(self.DEFAULT_F_RAMP_START)

        # Checkbuttons
        reversal_time_check = self.DEFAULT_REVERSAL_TIME_CHECK
        self.checkbutton_reversal_time.state = reversal_time_check
        self.checkbutton_F_ramp.state = self.DEFAULT_F_RAMP_CHECK

        validators.override_entry_validations(self.entry_list)


# End
