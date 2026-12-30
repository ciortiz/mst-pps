"""Controller for RFP and tokamak waveform generation."""

import tkinter as tk
from tkinter import messagebox

from ..model import operations
from ..model.templates import (
        load_parameters,
        save_parameters,
        TemplateModel,
)
from ..model.validators import (
        full_limits_validator, full_order_validator, template_errors
)
from ..view import validators
from ..view.operations import OscillationDialog
from shared.validation import Validation, watch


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
        variables = {
                str(getattr(page, name)): name for name in page.parameters
                if name.startswith('var_')
        }
        self.entries = {}
        self.initial = {}
        for entry in page.entry_list:
            name = variables[str(entry['textvariable'])]
            self.entries[name] = entry
            self.initial[name] = float(entry.get())
            watch(entry, self.validate_fields)
        if page.mode == 'RFP':
            page.checkbutton_F_ramp.command = self.update_ramp
            page.checkbutton_reversal_time.command = self.update_reversal
        page.button_preview.configure(command = self.preview_waveforms)
        page.button_clear.configure(command = self.clear_changes)
        page.button_previous.configure(command = lambda: self.restore(1))
        for event in ('<Button-1>', '<Return>', '<space>'):
            page.settings_link.bind(event, self.open_settings)
        self.update_buttons()

    def update_reversal(self):
        """Recheck timing when restoring the empirical reversal time."""
        self.page.check_reversal_time()
        if self.page.checkbutton_reversal_time.state:
            self.validate_fields()

    def update_ramp(self):
        """Recheck the active timing constraints when Ramp F changes."""
        self.page.check_F_ramp()
        self.validate_fields()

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
        validators.clear_feedback(page)

    def open_settings(self, event = None):
        """Open this tab's independent oscillation settings."""
        stop = (self.page.var_flattop_end if self.page.mode == 'RFP'
                else self.page.var_BP_flattop_end)
        try:
            ramp_down = stop.get()
        except (tk.TclError, ValueError):
            ramp_down = None
        return OscillationDialog(
                self.page.view.view_root, self.page.mode, self.settings,
                self.apply_settings, ramp_down
        )

    def apply_settings(self, settings, preview = False):
        """Check combined demand before accepting oscillation settings."""
        values = self.validate_fields()
        if values is None:
            raise ValueError(self.page.label_notice['text'])
        self.build(values, settings)
        if not preview:
            self.settings = settings

    def validate_fields(self, event = None, editing = False):
        """Show independent input and timing errors together."""
        check = Validation(event, editing)
        values = {}
        for name, entry in self.entries.items():
            if entry.instate(['disabled']):
                # Inactive controls must not trap the operator in an error.
                entry.configure(style = 'Valid.TEntry')
                if not entry.get() or (entry.get() in ('-', '.', '-.')):
                    entry.replace_value(self.initial[name])
            if name.endswith(('_time', '_start', '_end')):
                values[name] = check.time(entry)
            else:
                values[name] = check.number(entry, entry.digits)
        for name in self.page.parameters:
            if name.startswith('checkbutton_'):
                values[name] = getattr(self.page, name).state
        for message, names in template_errors(values):
            timing = any(
                    name.endswith(('_time', '_start', '_end'))
                    for name in names
            )
            report = check.compare if timing else check.reject
            report(message, *(self.entries[name] for name in names))
        valid = check.show(self.page.label_notice)
        self.page.button_preview.configure(
                state = 'normal' if valid else 'disabled'
        )
        return values if valid else None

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
        values = self.validate_fields()
        if values is None:
            return
        enabled = self.page.checkbutton_oscillations.state
        try:
            waves = self.build(values, self.settings if enabled else None)
        except ValueError as error:
            self.page.label_notice.configure(text = str(error))
            return

        stop = 'var_flattop_end' if self.page.mode == 'RFP' else (
                'var_BP_flattop_end'
        )
        interval = (TemplateModel.BP_FLATTOP_START, values[stop])
        self.accept(*waves, interval = interval)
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
