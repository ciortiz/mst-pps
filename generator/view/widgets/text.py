"""Validated waveform controls."""

import numpy as np

from generator.model.validators import (
        BP_limits_validator,
        BT_limits_validator,
        order_validator,
)
from shared.widgets import Text


class ValidatedText(Text):
    """Waveform editor with validation on focus loss."""
    def __init__(self, master, styler, view, **kwargs):
        """
        Args
        ----
        master (tkinter.Widget):
            Parent frame for the text box.
        styler (shared.cosmetics.Styler):
            Fonts and colors for the editor.
        view (generator.view.main.View):
            Generator interface supplying the model and field limits.
        **kwargs:
            Text widget and grid options.
        """
        super().__init__(master, styler, **kwargs)
        self.view = view
        self.configure(height = 7, width = 16, wrap = 'none', setgrid = False)
        self.edit_modified(False)

    @property
    def is_updated(self):
        """Check the displayed text against the last plotted text."""
        return self.get('1.0', 'end-1c') == self.plotted_text

    def display(self, array):
        """Synchronise the text with the current plot without creating edits."""
        self.plotted_text = self.view.model.array_to_str(array)
        if not self.is_updated:
            self.delete('1.0', 'end')
            self.insert('1.0', self.plotted_text)
        self.edit_modified(False)
        self.validation = 'success'
        self.update_text_style(self.validation)

    def focus_out_validator(self):
        """Parse the live contents and check order and bounds after rounding."""
        array = self.view.model.str_to_array(self.get('1.0', 'end-1c'))
        self.errors = []
        if array is False:
            self.errors.append('syntax failure')
        else:
            constants = self.view.constants
            # Preserve the precision of untouched, locally loaded waveforms.
            if not self.is_updated:
                array[:, 0] = np.round(array[:, 0], constants.TIME_DECIMALS)
                array[:, 1] = np.round(array[:, 1], constants.CURRENT_DECIMALS)
            if not order_validator(array):
                self.errors.append('order failure')
            if not self.check_limits(array, constants):
                self.errors.append('limits failure')
        self.validation = self.errors[0] if self.errors else 'success'
        self.update_text_style(self.validation)
        return array

    def update_text_style(self, outcome):
        """
        Update the text's cosmetics.

        Args
        ----
        outcome (str):
            Specifier of the validation outcome.
        """
        current_fg = self.cget('foreground')

        if outcome == 'success':
            if current_fg != self.colors['input fg']:
                self.configure(
                        foreground = self.colors['input fg'],
                        selectforeground = self.colors['select fg'],
                        highlightbackground = self.colors['border'],
                        highlightcolor = self.colors['primary']
                )
        else:
            danger_color = self.colors['danger']
            if current_fg != danger_color:
                self.configure(
                        foreground = danger_color,
                        selectforeground = danger_color,
                        highlightbackground = danger_color,
                        highlightcolor = danger_color
                )


class ValidatedBTText(ValidatedText):
    """Text widget bound to the candidate BT waveform."""
    check_limits = staticmethod(BT_limits_validator)


class ValidatedBPText(ValidatedText):
    """Text widget bound to the candidate BP waveform."""
    check_limits = staticmethod(BP_limits_validator)


# End
