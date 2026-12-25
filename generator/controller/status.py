"""Controller for the machine-status display."""

import logging
from tkinter import messagebox


class StatusController:
    """Controller for the dynamic machine-status display."""
    def __init__(self, view, subscriber):
        """
        Args
        ----
        view (generator.view.main.View):
            Generator interface containing the status and commit panels.
        subscriber (shared.labview_listener.LabVIEWSubscriber):
            Source of the latest machine state and shot number.
        """
        self.view = view
        self.subscriber = subscriber
        self.display = view.status_display
        self.update_all()

    def update_all(self):
        """Update all dynamic labels with PLC data."""
        shot_number = self.subscriber.shot_number
        state = self.subscriber.state

        self.display._config_labels(
                self.display.label_dynamic_shot_number, shot_number
        )
        self.display._config_labels(
                self.display.label_dynamic_machine_state, state
        )

        if not self.subscriber.is_alive:
            messagebox.showerror(
                    'Fatal Error',
                    'The subscriber to the PLC-LabVIEW broadcast has'
                    ' perished due to irreparable network-related issues.'
                    ' Sans a broadcast, the signal generator cannot be'
                    ' safely operated. The interface shall now close.'
            )
            logging.critical(
                    'Lost subscriber to the PLC-LabVIEW broadcast. The'
                    ' graphical interface shall now close to prevent the'
                    ' unsafe operation of the signal generator.'
            )
            self.view.destroy()
            return
        elif not self.subscriber.message_received:
            self.display.notify_no_message()

            self.display._config_commit('state', 'disabled')
            self.display._config_commit('style', 'Locked.Danger.TButton')
        else:
            if getattr(self.display, '_notify_no_message_has_run', True):
                # Reset `RunOnce` flag so method can run again if needed
                setattr(self.display, '_notify_no_message_has_run', False)

                self.display._config_commit('style', 'Success.TButton')
                self.view.commit_panel.sync_commit_state()

        self.timer = self.display.master.after(1000, self.update_all)


# End
