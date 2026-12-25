"""
Herein we define the core controller that defines the user's interactions
with all aspects of the receiver interface.
"""

from concurrent.futures import ThreadPoolExecutor
import logging
from tkinter import messagebox

from receiver.controller.commit import CommitController
from receiver.controller.plot import PlotController
from receiver.controller.root import RootController
from receiver.controller.status import StatusController
from receiver.model.shots import write_shot
from shared.config import TEST_MODE


class Controller:
    """Canonical controller for the receiver application."""
    def __init__(self, view, model):
        """
        Initialise the controllers for the receiver application and
        execute asynchronous routines.

        Args
        ----
        view (receiver.view.main.View):
            Canonical view that generates the receiver interface.
        model (receiver.model.main.Model):
            Canonical model that instantiates all models for the receiver.
        """
        self.view = view
        self.model = model

        self.archive = ThreadPoolExecutor(max_workers = 1)
        self.writes = {}
        self.controller_status = StatusController(
                view_status = self.view.view_status,
                model_status = self.model.model_status
        )
        self.controller_plot = PlotController(
                view_plot = self.view.view_plot,
                model_plot = self.model.model_plot
        )
        self.controller_commit = CommitController(
                view_commit = self.view.view_commit,
                model_commit = self.model.model_commit,
                controller_plot = self.controller_plot,
                allowed = self.programming_allowed,
                locked = self.in_lockout,
                reset_generator = self.model.reset_generator
        )
        self.controller_root = RootController(
                self.view.view_root, self.controller_commit,
                self.controller_plot
        )

        self.controller_plot.update_plot(  # initialise the plot
                self.model.model_commit.committed_state,
                self.model.model_commit.candidate_state
        )

        self.controller_commit.initialise()
        self.view.view_root.after(200, self.monitor_shutdown)

        # Queue asynchronous routines
        self.plc_timer = self.view.view_status.after(
                1000, self.async_plc_updates
        )
        self.file_timer = self.view.view_plot.after(
                2500, self.async_poll_common
        )

        self.view.mainloop()  # begin the main `tkinter` thread

    def in_lockout(self):
        """Respect the charging lockout for lifecycle uploads as well."""
        status = self.model.model_status
        if (not TEST_MODE and status.subscriber.last_broadcast is None
                and not self.controller_commit.closing):
            return True
        return (status.get_subscriber_status() and status.get_message_status()
                and status.lockout_status(status.get_machine_state()))

    def programming_allowed(self):
        """Recheck the PLC lockout immediately before a user request."""
        status = self.model.model_status
        return (not self.controller_commit.closing
                and status.get_subscriber_status()
                and status.get_message_status()
                and not status.lockout_status(status.get_machine_state()))

    def monitor_shutdown(self):
        """Report archive errors and wait for zeroing and any pending shot."""
        for future in list(self.writes):
            if future.done():
                shot = self.writes.pop(future)
                if future.exception():
                    logging.error(
                            'MDSplus shot %s: %s', shot, future.exception()
                    )
                    messagebox.showerror(
                            'MDSplus write failed',
                            f'Shot {shot}: {future.exception()}'
                    )
        root = self.view.view_root
        if (self.controller_commit.zeroed and not self.writes
                and self.model.model_shots.pending is None):
            self.view.view_status.after_cancel(self.plc_timer)
            self.view.view_plot.after_cancel(self.file_timer)
            self.archive.shutdown()
            root.destroy()
            return
        root.after(200, self.monitor_shutdown)

    def async_plc_updates(self):
        """Update the receiver interface with real-time PLC data."""
        shot_number = self.model.model_status.get_shot_number()
        machine_state = self.model.model_status.get_machine_state()

        # Set up flags based on the intercepted PLC data
        message_received = self.model.model_status.get_message_status()
        in_lockout = self.model.model_status.lockout_status(machine_state)

        commit = self.model.model_commit
        subscriber = self.model.model_status.subscriber
        if not TEST_MODE:
            valid = message_received and subscriber.is_alive
            sample = subscriber.last_broadcast if valid else None
            confirmed = (
                    sample is not None and not self.controller_commit.busy
                    and commit.confirmed and commit.confirmed_at <= sample[2]
            )
            result = self.model.model_shots.observe(
                    sample,
                    commit.committed_state if confirmed else None
            )
            if result:
                shot, demand = result
                future = self.archive.submit(write_shot, shot, demand)
                self.writes[future] = shot

        if self.controller_commit.waiting:
            self.controller_commit.initialise()
        if self.controller_commit.closing:
            self.plc_timer = self.view.view_status.after(
                    1000, self.async_plc_updates
            )
            return
        self.controller_status.update_status_panel(
                controller_root = self.controller_root,
                shot_number=shot_number,
                machine_state=machine_state,
                lockout_bool = in_lockout,
                message_bool = message_received
        )
        controller = self.controller_commit
        if not controller.busy and not controller.waiting:
            self.view.view_commit.lock_unlock_commit(
                    commit_status = self.model.model_commit.commit_status,
                    in_lockout=in_lockout,
                    message_received=message_received
            )

        self.plc_timer = self.view.view_status.after(
                1000, self.async_plc_updates
        )

    def async_poll_common(self):
        """Download data from the common file and display to the user."""
        commit = self.model.model_commit
        if (not self.controller_commit.closing and commit.confirmed
                and commit.commit_status != 'uploading'):
            if self.model.has_new_data():
                self.controller_plot.update_plot(
                        self.model.model_commit.committed_state,
                        self.model.model_commit.candidate_state
                )
                self.model.model_commit.commit_status = 'ready'
        self.file_timer = self.view.view_plot.after(
                2500, self.async_poll_common
        )


# End
