"""View for the tokamak template controls."""

import tkinter as tk

from generator.view import validators, widgets
from generator.view.templates import TemplateWaveformsPage


class Tokamak(TemplateWaveformsPage):
    """Tokamak waveform generator."""

    ### Interface initialisation ###
    parameters = (
            'var_plasma_current',
            'var_BP_flattop_end',
            'var_BP_waveform_end',
            'var_toroidal_field',
            'var_bias_amplitude',
            'var_corecock_amplitude',
            'var_corecock_end',
    )

    def __init__(self, view, master):
        """
        Initialise the interface for generating tokamak plasma waveforms.

        Args
        ----
        view (generator.view.main.View):
            Instance of the signal generator interface.
        master (tkinter.Widget):
            Parent widget.
        """
        super().__init__(view, master)
        self.prev_dir = self.constants.TOKAMAK_PREV_DIR

        self.init_defaults()
        self.init_basic_controls()
        self.init_advanced_controls()

        self.init_oscillations('Tokamak', 2)
        self.set_to_default()

    def init_defaults(self):
        """Initialise default parameters."""
        # Basic parameters
        self.DEFAULT_PLASMA_CURRENT = 50.  # kA
        self.DEFAULT_BP_FLATTOP_END = 40.  # ms
        self.DEFAULT_BP_WAVEFORM_END = 45.  # ms
        self.DEFAULT_TOROIDAL_FIELD = 1300.  # G

        # Advanced parameters
        self.DEFAULT_BIAS_AMPLITUDE = 0.  # kA
        self.DEFAULT_CORECOCK_AMPLITUDE = 24.  # kA
        self.DEFAULT_CORECOCK_END = 100.  # ms

    def init_basic_controls(self):
        """Initialise the basic-controls interface."""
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
        self.entry_list.append(self.entry_plasma_current)

        self.bias_amplitude()
        self.var_BP_flattop_end = tk.DoubleVar()
        self.var_BP_waveform_end = tk.DoubleVar()
        self.rampdown_interval(
                2, self.var_BP_flattop_end, self.var_BP_waveform_end
        )
        self.separator(self.frame_basic, 3)

        # Toroidal field
        self.label_toroidal_field = self._custom_label(
                self.frame_basic,
                text = 'Toroidal field (G):',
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
        self.entry_list.append(self.entry_toroidal_field)

    def init_advanced_controls(self):
        """Initialise the core-cocking controls."""

        # Core-cocking amplitude
        self.label_corecock_amplitude = self._custom_label(
                self.frame_advanced,
                text = 'Core-cocking amplitude (kA):',
                row = 0, column = 0
        )
        self.var_corecock_amplitude = tk.DoubleVar()
        self.entry_corecock_amplitude = self._custom_entry(
                widgets.ValidatedBTEntry,
                master = self.frame_advanced,
                is_absolute = True,
                textvariable = self.var_corecock_amplitude,
                row = 0, column = 1
        )
        self.entry_list.append(self.entry_corecock_amplitude)

        self._custom_label(
                self.frame_advanced, text = 'Stop core-cocking (ms):',
                row = 1, column = 0
        )
        self.var_corecock_end = tk.DoubleVar()
        self.entry_corecock_end = self._custom_entry(
                widgets.ValidatedTimeEntry, self.frame_advanced,
                self.var_corecock_end, row = 1, column = 1
        )
        self.entry_list.append(self.entry_corecock_end)

    def set_to_default(self):
        """Reset entries to default values."""
        # Basic parameters
        self.var_plasma_current.set(self.DEFAULT_PLASMA_CURRENT)
        self.var_BP_flattop_end.set(self.DEFAULT_BP_FLATTOP_END)
        self.var_BP_waveform_end.set(self.DEFAULT_BP_WAVEFORM_END)
        self.var_toroidal_field.set(self.DEFAULT_TOROIDAL_FIELD)

        # Advanced parameters
        self.var_bias_amplitude.set(self.DEFAULT_BIAS_AMPLITUDE)
        self.var_corecock_amplitude.set(self.DEFAULT_CORECOCK_AMPLITUDE)
        self.var_corecock_end.set(self.DEFAULT_CORECOCK_END)

        validators.override_entry_validations(self.entry_list)


# End
