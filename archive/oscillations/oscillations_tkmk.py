"""
The following script creates the pop-up through which the user can adjust
parameters associated with periodic waveform shapes.

Notes:
    Lose tokamak-tab dependency on amplitude converters.
    Add functionality (combobox) to allow for different waveform shapes.
"""

import logging
import pickle
import tkinter as tk

import numpy as np

from generator.tkinter_apps import validators
from shared import cosmetics


class OscillationsPopup:
    """Pop-up for configuring parameters for oscillations."""
    def __init__(self, main_app):
        """
        Initialise the oscillations-controls interface.

        Args
        ----
        main_app (tkinter_app.MainApp):
            Instance of the signal generator interface.
        """
        self.main_app = main_app
        self.constants = main_app.constants
        self.prev_dir = self.constants.OFCD_TKMK_PREV_DIR
        self.entry_list = []

        self.init_defaults()
        self.init_popup()
        self.init_grid_weights()

        self.set_to_default()

    def init_defaults(self):
        """Initialise default parameters."""
        # BT
        self.DEFAULT_BT_TIME_1 = 15.  # ms
        self.DEFAULT_BT_AMPLITUDE_1 = 1.0  # (reversal parameter)^-1
        self.DEFAULT_BT_AMPLITUDE_2 = 1.0  # (reversal parameter)^-1
        self.DEFAULT_BT_FREQUENCY_1 = 275.  # Hz
        self.DEFAULT_BT_FREQUENCY_2 = 275.  # Hz
        self.DEFAULT_BT_PHASE = 0.

        # BP
        self.DEFAULT_BP_TIME_1 = 15.  # ms
        self.DEFAULT_BP_AMPLITUDE_1 = 10.  # kA
        self.DEFAULT_BP_AMPLITUDE_2 = 10.  # kA
        self.DEFAULT_BP_FREQUENCY_1 = 275.  # Hz
        self.DEFAULT_BP_FREQUENCY_2 = 275.  # Hz
        self.DEFAULT_BP_PHASE = 0.

    def init_popup(self):
        """Initialise and populate the pop-up."""
        self.popup = tk.Toplevel(bg = self.constants.COLORS['primary bg'])
        self.popup.wm_title('Oscillations Controls (Tokamak)')
        self.popup.resizable(True, True)

        self.init_high_level_interface(self.popup)
        self.init_BT_column()
        self.init_BP_column()

    def init_high_level_interface(self, master):
        """
        Initialise containers and high-level widgets for the pop-up.

        Args
        ----
        master (tkinter.Widget):
            Parent widget of the interface.
        """
        # Frames
        self.frame_popup = cosmetics.Frame(
                master, style = 'Secondary.TFrame',
                row = 0, column = 0, padx = 10, pady = 10, sticky = 'nswe'
        )
        self.frame_controls = cosmetics.Frame(
                self.frame_popup, style = 'Border.Secondary.TFrame',
                row = 0, column = 0, padx = 5, pady = (10, 2)
        )
        self.frame_entries = cosmetics.Frame(
                self.frame_controls, style = 'Secondary.TFrame',
                row = 0, column = 0, pady = (0, 2)
        )
#        self.frame_options = cosmetics.Frame(
#                self.frame_controls, style = 'Secondary.TFrame',
#                row = 1, column = 0, pady = (2, 0)
#        )
        self.frame_notice = cosmetics.Frame(
                self.frame_popup, style = 'Secondary.TFrame',
                row = 1, column = 0, padx = 5, pady = 1
        )
        self.frame_buttons = cosmetics.Frame(
                self.frame_popup, style = 'Secondary.TFrame',
                row = 2, column = 0, padx = 5, pady = (2, 3)
        )

        # Labels
        self.label_time_1 = cosmetics.Label(
                self.frame_entries,
                text = 'Start time (ms):',
                style = 'Secondary.TLabel',
                row = 0, column = 0, padx = (5, 3), pady = 5
        )
        self.label_amplitude_1 = cosmetics.Label(
                self.frame_entries,
                text = 'Initial amplitude:',
                style = 'Secondary.TLabel',
                row = 1, column = 0, padx = (5, 3), pady = 5
        )
        self.label_amplitude_2 = cosmetics.Label(
                self.frame_entries,
                text = 'Final amplitude:',
                style = 'Secondary.TLabel',
                row = 2, column = 0, padx = (5, 3), pady = 5
        )
        self.label_frequency_1 = cosmetics.Label(
                self.frame_entries,
                text = 'Initial frequency (Hz):',
                style = 'Secondary.TLabel',
                row = 3, column = 0, padx = (5, 3), pady = 5
        )
        self.label_frequency_2 = cosmetics.Label(
                self.frame_entries,
                text = 'Final frequency (Hz):',
                style = 'Secondary.TLabel',
                row = 4, column = 0, padx = (5, 3), pady = 5
        )
        self.label_phase = cosmetics.Label(
                self.frame_entries,
                text = 'Phase (pi-rad):',
                style = 'Secondary.TLabel',
                row = 5, column = 0, padx = (5, 3), pady = 5
        )
        self.label_notice = cosmetics.Label(
                self.frame_notice,
                text = '',
                style = 'Secondary.Danger.TLabel',
                row = 0, column = 0, sticky = 'we'
        )

        # Buttons
        self.button_default = cosmetics.Button(
                self.frame_buttons,
                text = 'Default',
                command = self.set_to_default,
                style = 'Solid.Secondary.TButton',
                row = 0, column = 0, padx = 12, pady = 3
        )
        self.button_previous = cosmetics.Button(
                self.frame_buttons,
                text = 'Previous',
                command = self.set_to_previous,
                style = 'Solid.Secondary.TButton',
                row = 0, column = 1, padx = 12, pady = 3
        )
        self.button_cancel = cosmetics.Button(
                self.frame_buttons,
                text = 'Cancel',
                command = self.cancel,
                style = 'Outlined.Danger.TButton',
                row = 0, column = 2, padx = 12, pady = 3
        )
        self.button_done = cosmetics.Button(
                self.frame_buttons,
                text = 'Done',
                command = self.done,
                style = 'Solid.Primary.TButton',
                row = 0, column = 3, padx = 12, pady = 3
        )

    def init_BT_column(self):
        """Initialise the BT-controls interface."""
        # Time T1
        self.var_BT_time_1 = tk.DoubleVar()
        self.entry_BT_time_1 = self._custom_entry(
                validators.ValidatedTimeEntry,
                master = self.frame_entries,
                textvariable = self.var_BT_time_1,
                row = 0, column = 1
        )
        self.entry_list.append(self.entry_BT_time_1)

        # Initial amplitude A1
        self.frame_BT_amplitude_1 = cosmetics.Frame(
                self.frame_entries, style = 'Secondary.TFrame',
                row = 1, column = 1, padx = (3, 5), pady = 5
        )
        self.var_BT_amplitude_1 = tk.DoubleVar()
        self.entry_BT_amplitude_1 = self._custom_entry(
                validators.ValidatedBTEntry,
                master = self.frame_BT_amplitude_1,
                converter = self.BT_amplitude_1_scaling,
                is_absolute = True,
                textvariable = self.var_BT_amplitude_1,
                row = 0, column = 0, padx = 2, pady = 0
        )
        self.entry_list.append(self.entry_BT_amplitude_1)
        self.label_BT_amplitude_1 = cosmetics.Label(
                self.frame_BT_amplitude_1,
                text = '(times F)',
                style = 'Secondary.TLabel',
                row = 0, column = 1, padx = 2
        )

        # Final amplitude A2
        self.frame_BT_amplitude_2 = cosmetics.Frame(
                self.frame_entries, style = 'Secondary.TFrame',
                row = 2, column = 1, padx = (3, 5), pady = 5
        )
        self.var_BT_amplitude_2 = tk.DoubleVar()
        self.entry_BT_amplitude_2 = self._custom_entry(
                validators.ValidatedBTEntry,
                master = self.frame_BT_amplitude_2,
                converter = self.BT_amplitude_2_scaling,
                is_absolute = True,
                textvariable = self.var_BT_amplitude_2,
                row = 0, column = 0, padx = 2, pady = 0
        )
        self.entry_list.append(self.entry_BT_amplitude_2)
        self.label_BT_amplitude_2 = cosmetics.Label(
                self.frame_BT_amplitude_2,
                text = '(times F)',
                style = 'Secondary.TLabel',
                row = 0, column = 1, padx = 2
        )

        # Initial frequency F1
        self.var_BT_frequency_1 = tk.DoubleVar()
        self.entry_BT_frequency_1 = cosmetics.FloatValidatedEntry(
                self.frame_entries,
                textvariable = self.var_BT_frequency_1,
                row = 3, column = 1, padx = (3, 5), pady = 5
        )

        # Final frequency F2
        self.var_BT_frequency_2 = tk.DoubleVar()
        self.entry_BT_frequency_2 = cosmetics.FloatValidatedEntry(
                self.frame_entries,
                textvariable = self.var_BT_frequency_2,
                row = 4, column = 1, padx = (3, 5), pady = 5
        )

        # Phase
        self.var_BT_phase = tk.DoubleVar()
        self.entry_BT_phase = cosmetics.FloatValidatedEntry(
                self.frame_entries,
                textvariable = self.var_BT_phase,
                row = 5, column = 1, padx = (3, 5), pady = 5
        )

    def init_BP_column(self):
        """Initialise the BP-controls interface."""
        # Time T1
        self.var_BP_time_1 = tk.DoubleVar()
        self.entry_BP_time_1 = self._custom_entry(
                validators.ValidatedTimeEntry,
                master = self.frame_entries,
                textvariable = self.var_BP_time_1,
                row = 0, column = 2
        )
        self.entry_list.append(self.entry_BP_time_1)

        # Initial amplitude A1
        self.frame_BP_amplitude_1 = cosmetics.Frame(
                self.frame_entries, style = 'Secondary.TFrame',
                row = 1, column = 2, padx = (3, 5), pady = 5
        )
        self.var_BP_amplitude_1 = tk.DoubleVar()
        self.entry_BP_amplitude_1 = self._custom_entry(
                validators.ValidatedBPEntry,
                master = self.frame_BP_amplitude_1,
                converter = self.BP_amplitude_1_scaling,
                is_absolute = True,
                textvariable = self.var_BP_amplitude_1,
                row = 0, column = 0, padx = 2, pady = 0
        )
        self.entry_list.append(self.entry_BP_amplitude_1)
        self.label_BP_amplitude_1 = cosmetics.Label(
                self.frame_BP_amplitude_1,
                text = '(sec. kA)',
                style = 'Secondary.TLabel',
                row = 0, column = 1, padx = 2
        )

        # Final amplitude A2
        self.frame_BP_amplitude_2 = cosmetics.Frame(
                self.frame_entries, style = 'Secondary.TFrame',
                row = 2, column = 2, padx = (3, 5), pady = 5
        )
        self.var_BP_amplitude_2 = tk.DoubleVar()
        self.entry_BP_amplitude_2 = self._custom_entry(
                validators.ValidatedBPEntry,
                master = self.frame_BP_amplitude_2,
                converter = self.BP_amplitude_2_scaling,
                is_absolute = True,
                textvariable = self.var_BP_amplitude_2,
                row = 0, column = 0, padx = 2, pady = 0
        )
        self.entry_list.append(self.entry_BP_amplitude_2)
        self.label_BP_amplitude_2 = cosmetics.Label(
                self.frame_BP_amplitude_2,
                text = '(sec. kA)',
                style = 'Secondary.TLabel',
                row = 0, column = 1, padx = 2
        )

        # Initial frequency F1
        self.var_BP_frequency_1 = tk.DoubleVar()
        self.entry_BP_frequency_1 = cosmetics.FloatValidatedEntry(
                self.frame_entries,
                textvariable = self.var_BP_frequency_1,
                row = 3, column = 2, padx = (3, 5), pady = 5
        )

        # Final frequency F2
        self.var_BP_frequency_2 = tk.DoubleVar()
        self.entry_BP_frequency_2 = cosmetics.FloatValidatedEntry(
                self.frame_entries,
                textvariable = self.var_BP_frequency_2,
                row = 4, column = 2, padx = (3, 5), pady = 5
        )

        # Phase
        self.var_BP_phase = tk.DoubleVar()
        self.entry_BP_phase = cosmetics.FloatValidatedEntry(
                self.frame_entries,
                textvariable = self.var_BP_phase,
                row = 5, column = 2, padx = (3, 5), pady = 5
        )

    def init_grid_weights(self):
        """Set weights to relevant widget cells."""
        container = [self.popup, self.frame_popup, self.frame_notice]
        for widget in container:
            cosmetics.resize_grid(widget)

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
        Custom short-hand for entries of the pop-up.

        Args
        ----
        entry_widget (validators.ValidatedEntry):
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
                bound_button = self.button_done,
                converter=converter,
                is_absolute=is_absolute,
                textvariable=textvariable,
                row=row, column=column, padx=padx, pady=pady, sticky=sticky
        )
        return entry_widget

    def BT_amplitude_scaling(self, amplitude):
        """
        Convert an input BT amplitude to primary-kA units. For BT
        oscillations, amplitudes are factors of the reversal parameter.

        Args
        ----
        amplitude (float):
            Amplitude being converted to primary-kA units.

        Returns
        -------
        float:
            Rounded amplitude in its corresponding primary-kA value.
        """
        order = self.constants.CURRENT_DECIMAL_ORDER
        BTW_to_ITpri = self.main_app.tokamak_page.BTW_to_ITpri()
        return np.round(amplitude * BTW_to_ITpri, order)

    def BT_amplitude_1_scaling(self):
        return self.BT_amplitude_scaling(self.var_BT_amplitude_1.get())

    def BT_amplitude_2_scaling(self):
        return self.BT_amplitude_scaling(self.var_BT_amplitude_2.get())

    def BP_amplitude_scaling(self, amplitude):
        """
        Convert an input BP amplitude to primary-kA units. For BP
        oscillations, amplitudes are specified in secondary-kA units.

        Args
        ----
        amplitude (float):
            Amplitude being converted to primary-kA units.

        Returns
        -------
        float:
            Rounded amplitude in its corresponding primary-kA value.
        """
        order = self.constants.CURRENT_DECIMAL_ORDER
        IP_to_IPpri = self.main_app.constants.IPPRI_TO_IP ** -1
        return np.round(amplitude * IP_to_IPpri, order)

    def BP_amplitude_1_scaling(self):
        return self.BP_amplitude_scaling(self.var_BP_amplitude_1.get())

    def BP_amplitude_2_scaling(self):
        return self.BP_amplitude_scaling(self.var_BP_amplitude_2.get())

    def set_to_default(self):
        """Reset entries to default values."""
        # BT
        self.var_BT_time_1.set(self.DEFAULT_BT_TIME_1)
        self.var_BT_amplitude_1.set(self.DEFAULT_BT_AMPLITUDE_1)
        self.var_BT_amplitude_2.set(self.DEFAULT_BT_AMPLITUDE_2)
        self.var_BT_frequency_1.set(self.DEFAULT_BT_FREQUENCY_1)
        self.var_BT_frequency_2.set(self.DEFAULT_BT_FREQUENCY_2)
        self.var_BT_phase.set(self.DEFAULT_BT_PHASE)

        # BP
        self.var_BP_time_1.set(self.DEFAULT_BP_TIME_1)
        self.var_BP_amplitude_1.set(self.DEFAULT_BP_AMPLITUDE_1)
        self.var_BP_amplitude_2.set(self.DEFAULT_BP_AMPLITUDE_2)
        self.var_BP_frequency_1.set(self.DEFAULT_BP_FREQUENCY_1)
        self.var_BP_frequency_2.set(self.DEFAULT_BP_FREQUENCY_2)
        self.var_BP_phase.set(self.DEFAULT_BP_PHASE)

        validators.override_entry_validations(self.entry_list)

    def set_to_previous(self):
        """Reload the interface with previously committed entries."""
        # BT
        self.var_BT_time_1.set(
                pickle.load(open(
                        self.prev_dir + 'var_BT_time_1.pkl',
                        'rb'
                ))
        )
        self.var_BT_amplitude_1.set(
                pickle.load(open(
                        self.prev_dir + 'var_BT_amplitude_1.pkl',
                        'rb'
                ))
        )
        self.var_BT_amplitude_2.set(
                pickle.load(open(
                        self.prev_dir + 'var_BT_amplitude_2.pkl',
                        'rb'
                ))
        )
        self.var_BT_frequency_1.set(
                pickle.load(open(
                        self.prev_dir + 'var_BT_frequency_1.pkl',
                        'rb'
                        ))
        )
        self.var_BT_frequency_2.set(
                pickle.load(open(
                        self.prev_dir + 'var_BT_frequency_2.pkl',
                        'rb'
                ))
        )
        self.var_BT_phase.set(
                pickle.load(open(
                        self.prev_dir + 'var_BT_phase.pkl',
                        'rb'
                ))
        )

        # BP
        self.var_BP_time_1.set(
                pickle.load(open(
                        self.prev_dir + 'var_BP_time_1.pkl',
                        'rb'
                ))
        )
        self.var_BP_amplitude_1.set(
                pickle.load(open(
                        self.prev_dir + 'var_BP_amplitude_1.pkl',
                        'rb'
                ))
        )
        self.var_BP_amplitude_2.set(
                pickle.load(open(
                        self.prev_dir + 'var_BP_amplitude_2.pkl',
                        'rb'
                ))
        )
        self.var_BP_frequency_1.set(
                pickle.load(open(
                        self.prev_dir + 'var_BP_frequency_1.pkl',
                        'rb'
                        ))
        )
        self.var_BP_frequency_2.set(
                pickle.load(open(
                        self.prev_dir + 'var_BP_frequency_2.pkl',
                        'rb'
                ))
        )
        self.var_BP_phase.set(
                pickle.load(open(
                        self.prev_dir + 'var_BP_phase.pkl',
                        'rb'
                ))
        )

        validators.override_entry_validations(self.entry_list)

    def write_to_prev_dir(self):
        """Inscribe parameters to pickle files in 'prev_dir'."""
        # BT
        pickle.dump(
                self.var_BT_time_1.get(), open(
                        self.prev_dir + 'var_BT_time_1.pkl',
                        'wb'
                )
        )
        pickle.dump(
                self.var_BT_amplitude_1.get(), open(
                        self.prev_dir + 'var_BT_amplitude_1.pkl',
                        'wb'
                )
        )
        pickle.dump(
                self.var_BT_amplitude_2.get(), open(
                        self.prev_dir + 'var_BT_amplitude_2.pkl',
                        'wb'
                )
        )
        pickle.dump(
                self.var_BT_frequency_1.get(), open(
                        self.prev_dir + 'var_BT_frequency_1.pkl',
                        'wb'
                )
        )
        pickle.dump(
                self.var_BT_frequency_2.get(), open(
                        self.prev_dir + 'var_BT_frequency_2.pkl',
                        'wb'
                )
        )
        pickle.dump(
                self.var_BT_phase.get(), open(
                        self.prev_dir + 'var_BT_phase.pkl',
                        'wb'
                )
        )

        # BP
        pickle.dump(
                self.var_BP_time_1.get(), open(
                        self.prev_dir + 'var_BP_time_1.pkl',
                        'wb'
                )
        )
        pickle.dump(
                self.var_BP_amplitude_1.get(), open(
                        self.prev_dir + 'var_BP_amplitude_1.pkl',
                        'wb'
                )
        )
        pickle.dump(
                self.var_BP_amplitude_2.get(), open(
                        self.prev_dir + 'var_BP_amplitude_2.pkl',
                        'wb'
                )
        )
        pickle.dump(
                self.var_BP_frequency_1.get(), open(
                        self.prev_dir + 'var_BP_frequency_1.pkl',
                        'wb'
                )
        )
        pickle.dump(
                self.var_BP_frequency_2.get(), open(
                        self.prev_dir + 'var_BP_frequency_2.pkl',
                        'wb'
                )
        )
        pickle.dump(
                self.var_BP_phase.get(), open(
                        self.prev_dir + 'var_BP_phase.pkl',
                        'wb'
                )
        )

    def cancel(self):
        """Terminate the pop-up without applying any changes."""
        self.popup.destroy()

    def generate_oscillation(
            self, T1, A1, A2, F1, F2, phase, TA, TB, rate = 10.
    ):
        """
        Generate an oscillation profile.

        Args
        ----
        T1 (float):
            Start time of the sampled profile, in ms.
        A1, A2 (float):
            Initial and final amplitudes.
        F1, F2 (float):
            Initial and final frequencies, in Hz.
        phase (float):
            Initial phase in multiples of pi radians.
        TA, TB (float):
            Reference interval for both ramps, in ms.
        rate (float):
            Number of samples per ms.
        """
        W1 = 2. * np.pi * F1 / 1e3
        W2 = 2. * np.pi * F2 / 1e3
        phase = np.pi * phase
        A_slope = (A2 - A1) / (TB - TA)
        W_slope = (W2 - W1) / (TB - TA)
        time = np.linspace(T1, TB, int((TB - T1) * rate))
        time_arg = time - T1

        A = A1 + (A_slope * time_arg)
        ARG = (W1 * time_arg) + (0.5 * W_slope * (time_arg ** 2)) + phase

        return time, A * np.sin(ARG)

    def done(self):
        """Apply controls changes and terminate the pop-up."""
        try:
            T1_opcd = self.var_BT_time_1.get()
            A1_opcd = self.BT_amplitude_scaling(self.var_BT_amplitude_1.get())
            A2_opcd = self.BT_amplitude_scaling(self.var_BT_amplitude_2.get())
            F1_opcd = self.var_BT_frequency_1.get()
            F2_opcd = self.var_BT_frequency_2.get()
            phase_opcd = self.var_BT_phase.get()

            T1_otcd = self.var_BP_time_1.get()
            A1_otcd = self.BP_amplitude_scaling(self.var_BP_amplitude_1.get())
            A2_otcd = self.BP_amplitude_scaling(self.var_BP_amplitude_2.get())
            F1_otcd = self.var_BP_frequency_1.get()
            F2_otcd = self.var_BP_frequency_2.get()
            phase_otcd = self.var_BP_phase.get()
        except (tk.TclError, ValueError):
            logging.error('Invalid inputs. Try again.')
            return

        # OPCD
        time_opcd, OPCD = self.generate_oscillation(
                T1_opcd, A1_opcd, A2_opcd, F1_opcd, F2_opcd, phase_opcd,
                self.main_app.tokamak_page.var_BT_flattop_start.get(),
                self.main_app.tokamak_page.var_BT_flattop_end.get()
        )
        OPCD[0] = 0
        OPCD[:-1] += self.main_app.tokamak_page.BTW_to_ITpri()
        OPCD[-1] = 0
        OPCD = np.transpose(np.array([time_opcd, OPCD]))
        self.main_app.field_entries.superimpose_with_BT(OPCD)

        # OTCD
        time_otcd, OTCD = self.generate_oscillation(
                T1_otcd, A1_otcd, A2_otcd, F1_otcd, F2_otcd, phase_otcd,
                self.main_app.tokamak_page.var_BP_flattop_start.get(),
                self.main_app.tokamak_page.var_BP_flattop_end.get()
        )
        OTCD = OTCD * np.sign(
                self.main_app.tokamak_page.var_plasma_current.get()
        )
        OTCD[0] = 0
        OTCD[:-1] += self.main_app.tokamak_page.IP_to_IPpri()
        OTCD[-1] = 0
        OTCD = np.transpose(np.array([time_otcd, OTCD]))
        self.main_app.field_entries.superimpose_with_BP(OTCD)
        for text in self.main_app.field_entries.text_list:
            text.on_focus_out()

        self.main_app.legitimise_candidates(
                self.main_app.field_entries.BT_to_array(),
                self.main_app.field_entries.BP_to_array()
        )
        self.write_to_prev_dir()
        self.popup.destroy()
