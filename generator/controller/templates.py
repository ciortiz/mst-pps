"""Controller for RFP and tokamak waveform generation."""

import tkinter as tk
from tkinter import messagebox

from generator.model import operations
from generator.model.templates import (
        load_parameters,
        save_parameters,
        TemplateModel,
)
from generator.model.validators import (
        full_limits_validator, full_order_validator
)
from generator.view import validators
from generator.view.operations import OscillationDialog


class TemplateController:
    """Controller for an individual template page."""
    def __init__(self, page, generate, accept):
        """
        Args
        ----
        page (generator.view.templates.TemplateWaveformsPage):
            Template page containing the current settings.
        generate (callable):
            Build BT and BP arrays from a TemplateModel instance.
        accept (callable):
            Pass the validated BT and BP arrays to the waveform editor.
        """
        self.page = page
        self.generate = generate
        self.accept = accept
        self.settings = operations.defaults(page.mode)
        try:
            self.history = load_parameters(page.prev_dir, page.parameters)
        except (ValueError, OSError) as error:
            self.history = []
            messagebox.showerror(f'{page.mode} preview history', str(error))
        page.button_preview.configure(command = self.preview_waveforms)
        page.button_clear.configure(command = self.clear_changes)
        page.button_previous.configure(command = lambda: self.restore(1))
        for event in ('<Button-1>', '<Return>', '<space>'):
            page.settings_link.bind(event, self.open_settings)
        self.update_buttons()

    def update_buttons(self):
        """Enable history controls only for available previews."""
        previous = 'normal' if len(self.history) > 1 else 'disabled'
        self.page.button_previous.configure(state = previous)

    def clear_changes(self):
        """Restore the latest preview or the initial settings on first use."""
        if self.history:
            self.restore(0)
        else:
            self.page.set_to_default()
            self.settings = operations.defaults(self.page.mode)
            self.page.checkbutton_oscillations.state = 0

    def restore(self, index):
        """Restore a preview without changing the plotted candidate."""
        snapshot = self.history[index]
        page = self.page
        values = snapshot['values']
        for name in page.parameters:
            if not name.startswith('checkbutton_'):
                getattr(page, name).set(values[name])
        if page.mode == 'RFP':
            page.checkbutton_reversal_time.state = 0
            page.compute_legacy_reversal_time()
            page.checkbutton_reversal_time.state = values[
                    'checkbutton_reversal_time'
            ]
            page.checkbutton_F_ramp.state = values['checkbutton_F_ramp']
        self.settings = snapshot.get('settings', operations.defaults(page.mode))
        page.checkbutton_oscillations.state = snapshot['enabled']
        validators.override_entry_validations(page.entry_list)

    def open_settings(self, event = None):
        """Open this tab's independent oscillation settings."""
        return OscillationDialog(
                self.page.view.root, self.page.mode, self.settings,
                self.apply_settings
        )

    def apply_settings(self, settings, preview = False):
        """Check combined demand before accepting oscillation settings."""
        self.build(self.parameters(), settings)
        if not preview:
            self.settings = settings

    def parameters(self):
        """Read all entries and toggles for a single template."""
        values = {}
        for name in self.page.parameters:
            control = getattr(self.page, name)
            if name.startswith('checkbutton_'):
                values[name] = control.state
            else:
                try:
                    values[name] = control.get()
                except tk.TclError as error:
                    raise ValueError('Check the template entries.') from error
        return values

    def build(self, values, settings):
        """Validate background points before optional interpolation."""
        model = TemplateModel(values)
        waves = self.generate(model)
        if not full_limits_validator(*waves, self.page.constants):
            raise ValueError(validators.LIMITS_ERROR_LABEL)
        if not full_order_validator(*waves):
            raise ValueError(validators.ORDER_ERROR_LABEL)
        if settings:
            return operations.oscillate(model, waves, settings)
        return waves

    def preview_waveforms(self):
        """Send valid waveforms to the editor and remember this preview."""
        outcome = validators.entry_validator(self.page.entry_list)
        if outcome != 'success':
            validators.validation_error_popup(self.page.view, outcome)
            return
        enabled = self.page.checkbutton_oscillations.state
        try:
            values = self.parameters()
            waves = self.build(values, self.settings if enabled else None)
        except ValueError as error:
            messagebox.showerror('Invalid template settings', str(error))
            return

        self.accept(*waves)
        snapshot = dict(
                values = values, enabled = enabled, settings = self.settings
        )
        self.history = [snapshot] + self.history[:1]
        self.update_buttons()
        try:
            save_parameters(self.page.prev_dir, self.history)
        except (OSError, ValueError) as error:
            messagebox.showerror('Cannot save preview settings', str(error))


# End
