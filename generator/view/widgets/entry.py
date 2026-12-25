"""Validated waveform controls."""

import numpy as np

from generator.model.validators import limits_validator, syntax_validator
from generator.view.validators import LIMITS_ERROR_LABEL, SYNTAX_ERROR_LABEL
from shared.widgets import FloatValidatedEntry


class ValidatedEntry(FloatValidatedEntry):
    """
    Boilerplate entry widget supporting sophisticated validations relevant
    to a signal generator interface.
    """
    def __init__(
            self,
            master,
            constants,
            bound_list,
            bound_label,
            bound_button,
            converter = None,
            is_absolute = False,
            **kwargs
    ):
        """
        Initialise a `cosmetics.FloatValidatedEntry` widget, and bind
        additional validation protocols.

        Args
        ----
        master (tkinter.Widget):
            Parent widget.
        constants (constants.ConstantsGenerator):
            Instance of the application's global-constants class.
        bound_list (list):
            List associated with this entry's validation scheme.
        bound_label (ttk.Label):
            Label associated with this entry's validation scheme.
        bound_button (ttk.Button):
            Button associated with operating using this entry's input.
        converter (callable):
            Callable expression that converts the entry value into the
            standard units of the signal generator (ms for time values and
            primary-kA for currents).
        is_absolute (bool):
            Flag identifying the entry value as an expected absolute value
            (true) or not (false).
        **kwargs:
            Additional keyword arguments inherited from the superclass
            `cosmetics.FloatValidatedEntry`.
        """
        self.constants = constants
        self.bound_list = bound_list
        self.bound_label = bound_label
        self.bound_button = bound_button
        self.converter = converter
        self.textvariable = kwargs.get('textvariable', None)
        self.validation = 'success'  # flag recording validation outcome

        super().__init__(
                master, width = self.width, is_absolute = is_absolute, **kwargs
        )
        self.bind('<FocusOut>', self.on_focus_out)

    def focus_out_validator(self):
        """
        Conduct a final set of validations on the entry value.

        Notes
        -----
        This method is intended to be overridden in subclasses to define
            specific validation logic.
        """
        pass

    def full_entry_validator(self, decimal_order, limits):
        """
        Helper method that conducts all validations on an entry value
        (intended to be called within the `focus_out_validator`).

        Args
        ----
        decimal_order (int):
            Decimal order to which to round the entry value.
        limits (tuple):
            Lower and upper limits on the entry value.
        """
        if self.is_validated:
            self.configure_widget()
            return
        self.is_validated = True

        proposal = self.get()
        if not syntax_validator(proposal):
            self.validation = 'syntax failure'
            self.configure_widget()
            return

        proposal = np.round(float(proposal), decimal_order)
        proposal = (  # ensure zeroes do not contain minus signs
                abs(proposal) if not self.is_absolute and
                proposal == 0 else proposal
        )
        self.textvariable.set(proposal)

        if not limits_validator(proposal, self.converter, *limits):
            self.validation = 'limits failure'
            self.configure_widget()
            return

        self.validation = 'success'
        self.configure_widget()

    def update_entry_style(self, style):
        """
        Update the entry widget's `ttk` style.

        Args
        ----
        style (str):
            Custom `ttk.Style` configuration for the entry.
        """
        if self['style'] != style:
            self.configure(style=style)

    def update_bound_widgets(self, state, text):
        """
        Update the bound label's text and bound button's state.

        Args
        ----
        state (str or int):
            State to which to set the bound button.
        text (str):
            Text to populate the bound label.
        """
        if self.bound_button['state'] != state:
            self.bound_button['state'] = state
        if self.bound_label['text'] != text:
            self.bound_label['text'] = text

    def configure_widget(self):
        """Configure the entry widget based on the validation outcome."""
        style = (
                f"{'Valid' if self.validation == 'success' else 'Invalid'}"
                ".TEntry"
        )

        self.update_entry_style(style)

    def configure_interface(self, outcomes_list):
        """
        Configure the entry widget's interface based on the validation
        outcomes of all relevant entry widgets.

        Args
        ----
        outcomes_list (list):
            List of validation outcomes from all relevant entry widgets.
        """
        error_labels = []

        if 'syntax failure' in outcomes_list:
            error_labels.append(SYNTAX_ERROR_LABEL)
        if 'limits failure' in outcomes_list:
            error_labels.append(LIMITS_ERROR_LABEL)

        if not error_labels:
            self.update_bound_widgets('normal', '')
        else:
            self.update_bound_widgets(
                    'disabled',
                    '\n'.join(error_labels)
            )

    def on_focus_out(self, event = None):
        """
        When the user focuses out of the entry widget, conduct all
        additional validations and configure the interface.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        self.focus_out_validator()
        all_outcomes = [e.validation for e in self.bound_list]
        self.configure_interface(all_outcomes)


class ValidatedTimeEntry(ValidatedEntry):
    """Entry widget for Time values."""
    width = 5

    def focus_out_validator(self):
        """Conduct a final set of validations on the entry value."""
        self.full_entry_validator(
                self.constants.TIME_DECIMALS, self.constants.TIME_INTERVAL
        )


class ValidatedBTEntry(ValidatedEntry):
    """Entry widget for BT values."""
    width = 8

    def focus_out_validator(self):
        """Conduct a final set of validations on the entry value."""
        self.full_entry_validator(
                self.constants.CURRENT_DECIMALS, self.constants.BT_LIMITS
        )


class ValidatedBPEntry(ValidatedEntry):
    """Entry widget for BP values."""
    width = 8

    def focus_out_validator(self):
        """Conduct a final set of validations on the entry value."""
        self.full_entry_validator(
                self.constants.CURRENT_DECIMALS, self.constants.BP_LIMITS
        )


# End
