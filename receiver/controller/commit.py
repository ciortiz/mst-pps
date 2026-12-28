"""Controller for the waveform-commit interface."""

from concurrent.futures import ThreadPoolExecutor
import logging
import os
from tkinter import messagebox

from shared.dialogs import ProgressDialog


class CommitController:
    """Serialise all programming requests, including the final zero demand."""
    def __init__(
            self, view_commit, model_commit, controller_plot, allowed, locked,
            reset_generator, confirm_forced_exit, listener_available
    ):
        """
        Bind the commit button and initialise a single programming worker.

        Args
        ----
        view_commit (receiver.view.commit.CommitView):
            View responsible for creating the commit interface.
        model_commit (receiver.model.commit.CommitModel):
            Model responsible for programming both channels.
        controller_plot (receiver.controller.plot.PlotController):
            Controller for updating the displayed waveforms.
        allowed, locked (callable):
            Check permission for a user request and the lifecycle lockout,
            respectively, against the latest PLC data.
        listener_available (callable):
            Check whether the PLC broadcast is available.
        reset_generator (callable):
            Program zeros and ignore the current common file on manual reset.
        confirm_forced_exit (callable):
            Ask whether to abandon an incomplete shutdown.
        """
        self.view_commit = view_commit
        self.model_commit = model_commit
        self.controller_plot = controller_plot
        self.allowed = allowed
        self.locked = locked
        self.listener_available = listener_available
        self.reset_generator = reset_generator
        self.confirm_forced_exit = confirm_forced_exit
        self.prompting = False
        self.worker = ThreadPoolExecutor(max_workers = 1)
        self.closing = False
        self.zeroed = False
        self.busy = False
        self.waiting = False
        self.starting = True
        self.view_commit.button_commit.configure(command = self.upload_data)

    def initialise(self):
        """Apply the same zero-demand program on startup and shutdown."""
        if self.locked():
            self.waiting = True
            self.view_commit.configure_commit_panel('locked')
            self.view_commit.label_progress.configure(
                    text = 'Waiting to zero...'
            )
            return
        self.waiting = False
        self._start(True)

    def upload_data(self):
        """Submit the current candidates outside the main Tk thread."""
        if (self.allowed() and self.model_commit.confirmed
                and self.model_commit.commit_status == 'ready'):
            self._start(False)

    def can_reset(self):
        """Allow manual resets only with valid status and an idle worker."""
        return self.allowed() and not (self.waiting or self.busy)

    def reset(self):
        """Program zero demand and wait for a new publication."""
        if self.can_reset():
            dialog = ProgressDialog(
                    self.view_commit.winfo_toplevel(), 'PPS Signal Receiver',
                    'Resetting function generator...'
            )
            self._start(True, dialog)

    def shutdown(self):
        """Wait for any active program before submitting the final zeros."""
        if self.closing:
            self.offer_forced_exit('The receiver is still shutting down.')
            if self.waiting:
                self.cancel_shutdown()
        elif not self.listener_available():
            self.locked_exit()
        else:
            self.closing = True
            if not self.busy:
                self.initialise()

    def locked_exit(self):
        """Explain why normal shutdown needs a working listener."""
        self.offer_forced_exit(
                'Programming is locked. The receiver cannot reset the '
                'function generator to complete standard shutdown.'
        )

    def cancel_shutdown(self):
        """Cancel a queued shutdown without cancelling initial setup."""
        self.closing = False
        self.waiting = self.starting

    def offer_forced_exit(self, reason):
        """Only an explicit Quit anyway can bypass the worker shutdown."""
        if self.prompting:
            return
        self.prompting = True
        try:
            if self.confirm_forced_exit(reason):
                # Executor threads may be blocked in instrument or tree I/O.
                os._exit(1)
        finally:
            self.prompting = False

    def _start(self, zero, dialog = None):
        """Queue a zero-demand reset or a routine candidate upload."""
        if self.busy:
            return
        self.busy = True
        self.model_commit.commit_status = 'uploading'
        self.view_commit.configure_commit_panel('uploading')
        if zero:
            self.view_commit.label_progress.configure(
                    text = 'Programming zeros...'
            )
        if dialog:
            future = self.worker.submit(self.reset_generator)
            dialog.after(200, lambda: self.monitor_upload(future, zero, dialog))
        else:
            future = self.worker.submit(self.model_commit.program, zero)
            self.monitor_upload(future, zero)

    def monitor_upload(self, future, zero, dialog = None):
        """
        Handle programming results on the main thread.

        Args
        ----
        future (concurrent.futures.Future):
            Result of the active programming request.
        zero (bool):
            True for a startup, reset or shutdown request.
        dialog (ProgressDialog):
            Optional feedback window for manual resets.
        """
        if not future.done():
            self.view_commit.after(
                    100, lambda: self.monitor_upload(future, zero, dialog)
            )
            return

        self.starting = False
        self.view_commit.progressbar_progress.stop()
        error = future.exception()
        if dialog:
            if error or self.closing:
                dialog.destroy()
            else:
                dialog.complete('Function generator reset')
        if error:
            logging.error('PPS programming failed: %s', error)
            status = 'failed'
        else:
            status = 'waiting' if zero else 'done'
        self.model_commit.commit_status = status
        self.view_commit.configure_commit_panel(
                'locked' if status == 'ready' and not self.allowed() else status
        )
        self.busy = False
        if self.closing:
            if not zero:
                self.initialise()
            elif error:
                self.closing = False
                self.offer_forced_exit(f'Zero demand unconfirmed. {error}')
            else:
                self.zeroed = True
                self.worker.shutdown()
            return

        if error:
            messagebox.showerror(
                    'PPS demand unknown',
                    f'{error}\nCheck the instrument and use '
                    'Tools -> Reset Generator.'
            )
        else:
            self.controller_plot.update_plot(
                    self.model_commit.committed_state,
                    self.model_commit.candidate_state
            )


# End
