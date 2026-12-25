"""Controller for editing and committing candidate waveforms."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import logging
from tkinter import messagebox

import numpy as np

from generator.controller import files
from generator.model.operations import arithmetic
from generator.view import validators
from generator.view.operations import ArithmeticDialog
from shared.dialogs import ProgressDialog


class CommitController:
    """Controller for the waveform-commit interface."""
    def __init__(self, view, model):
        """
        Bind the candidate controls and file operations.

        Args
        ----
        view (generator.view.main.View):
            Canonical view containing the waveform editor and plot.
        model (generator.model.main.Model):
            Model containing candidate, committed and previous demand.
        """
        self.view = view
        self.model = model
        menu = view.menubar
        menu.file.entryconfigure('Load', command = self.load_file)
        menu.file.entryconfigure('Save', command = self.save_file)
        menu.operate.entryconfigure('Arithmetic', command = self.arithmetic)
        menu.operate.entryconfigure(
                'Zero waveforms', command = self.zero_waveforms
        )
        view.commit_panel.button_commit.configure(
                command = self.commit_candidates
        )
        buttons = view.button_panel
        buttons.button_clear.configure(command = self.clear_candidates)
        buttons.button_revert.configure(command = self.revert_candidates)
        self.texts = view.field_entries.text_list
        for text in self.texts:
            text.bind('<<Modified>>', self.on_edit)
            text.bind('<FocusOut>', self.update_candidates, add = '+')
        view.commit_panel.button_commit.bind(
                '<ButtonPress-1>', self.focus_editor_out
        )

    def focus_editor_out(self, event):
        """Let a click leave the editor, without submitting unreviewed edits."""
        if self.view.root.focus_get() in self.texts:
            self.view.root.focus_set()
            if not all(text.is_updated for text in self.texts):
                return 'break'

    def on_edit(self, event):
        """Invalidate Commit on any change, including paste and deletion."""
        text = event.widget
        if not text.edit_modified():
            return
        text.edit_modified(False)
        self.view.commit_panel.sync_commit_state()
        if not text.is_updated:
            self.view.label_notice.configure(
                    text = validators.UPDATE_WARNING_LABEL,
                    style = 'Primary.Warning.TLabel'
            )
        elif all(t.is_updated for t in self.texts):
            self.view.field_entries.reload_field_entries()

    def load_file(self):
        """Load locally saved waveforms."""
        files.load_local(self.view, self.legitimise_candidates)

    def save_file(self):
        """Locally save waveforms."""
        if not all(text.is_updated for text in self.texts):
            self.view.root.focus_set()
            self.view.root.after_idle(files.save_local, self.view)
            return
        files.save_local(self.view)

    def arithmetic(self):
        """Validate pending text edits before opening the arithmetic dialog."""
        self.view.root.focus_set()
        self.update_candidates()
        if all(text.is_updated for text in self.texts):
            ArithmeticDialog(self.view.root, self.apply_arithmetic)

    def apply_arithmetic(self, values, preview = False):
        """Check the operation and replace only the selected candidate."""
        state = self.model.temp_state
        waves = [state.bt_wave, state.bp_wave]
        index = 0 if values[1] == 'BT' else 1
        waves[index] = arithmetic(waves[index], *values)
        if not preview:
            self.legitimise_candidates(*waves)

    def zero_waveforms(self):
        """Revert candidate waveforms to the zero state."""
        dummy = deepcopy(self.model.zero_state)
        BT_arr, BP_arr = dummy.bt_wave, dummy.bp_wave

        self.legitimise_candidates(BT_arr, BP_arr)

    def clear_candidates(self):
        """Revert candidates to the committed state."""
        dummy = deepcopy(self.model.commit_state)
        BT_arr, BP_arr = dummy.bt_wave, dummy.bp_wave

        self.legitimise_candidates(BT_arr, BP_arr, False)

    def revert_candidates(self):
        """Revert candidates to the previously committed state."""
        dummy = deepcopy(self.model.revert_state)
        BT_arr, BP_arr = dummy.bt_wave, dummy.bp_wave

        self.legitimise_candidates(BT_arr, BP_arr)

    def update_candidates(self, event = None):
        """Apply both fields together only after successful validation."""
        if all(text.is_updated for text in self.texts):
            return
        arrays = self.validate_fields()
        if arrays is not None:
            self.legitimise_candidates(*arrays)

    def validate_fields(self):
        """Return the waveform pair or display the validation errors inline."""
        arrays = [text.focus_out_validator() for text in self.texts]
        messages = {
                'syntax failure': validators.SYNTAX_ERROR_LABEL,
                'order failure': validators.ORDER_ERROR_LABEL,
                'limits failure': validators.LIMITS_ERROR_LABEL
        }
        outcomes = {text.validation for text in self.texts}
        errors = [
                label for code, label in messages.items() if code in outcomes
        ]
        if errors:
            self.view.label_notice.configure(
                    text = '\n'.join(errors), style = 'Primary.Danger.TLabel'
            )
            self.view.commit_panel.button_commit.configure(state = 'disabled')
            return None
        return arrays

    def legitimise_candidates(
            self,
            BT_arr,
            BP_arr,
            commit_is_needed = True
    ):
        """
        Redefine temporary-state variables and make the interface respond
        to the new candidate waveforms.

        Args
        ----
        BT_arr (array-like):
            BT-field waveform.
        BP_arr (array-like):
            BP-field waveform.
        commit_is_needed (bool):
            Specifies whether a commit is needed.
        """
        self.model.temp_state.bt_wave = BT_arr
        self.model.temp_state.bp_wave = BP_arr

        self.model.commit_is_needed = commit_is_needed
        self.view.field_entries.reload_field_entries()
        self.view.magnetics_plot.update_plot()
        self.view.commit_panel.sync_commit_state()

    def commit_candidates(self):
        """Only publish the exact validated pair currently on the plot."""
        panel = self.view.commit_panel
        panel.sync_commit_state()
        if panel.button_commit.instate(['disabled']):
            return
        arrays = self.validate_fields()
        if arrays is None:
            return
        state = self.model.temp_state
        pairs = zip(arrays, (state.bt_wave, state.bp_wave))
        if not all(np.array_equal(array, plotted) for array, plotted in pairs):
            self.legitimise_candidates(*arrays)
            return

        panel.busy = True
        panel.sync_commit_state()
        progress = ProgressDialog(
                self.view.root, 'PPS Signal Generator',
                'Committing waveforms...'
        )
        with ThreadPoolExecutor(max_workers = 1) as worker:
            future = worker.submit(self.model.commit_candidates)

            def monitor():
                if not future.done():
                    progress.after(40, monitor)
                elif future.exception():
                    progress.destroy()
                else:
                    self.model.commit_is_needed = False
                    self.view.magnetics_plot.update_plot()
                    progress.complete('Waveforms committed')

            progress.after(150, monitor)
            progress.wait_window()
        panel.busy = False
        panel.sync_commit_state()
        if future.exception():
            logging.error('Failed to commit waveforms: %s', future.exception())
            messagebox.showerror('Commit failed', str(future.exception()))


# End
