"""Controller for the machine-status display."""

from shared.utils import configure_widget


class StatusController:
    """Controller for the dynamic machine-status display."""
    def __init__(self, view, subscriber, poll):
        self.poll = poll
        self.view_status = view.view_status
        self.view_commit = view.view_commit
        self.subscriber = subscriber
        self.update_status_panel()

    def update_status_panel(self):
        """Update the display and lock Commit when PLC data are unavailable."""
        subscriber = self.subscriber
        self.view_status.update_dynamic_labels(
                subscriber.shot_number, subscriber.state
        )
        available = subscriber.is_alive and subscriber.message_received
        style = 'Success.TButton' if available else 'Locked.Danger.TButton'
        configure_widget(self.view_commit.button_commit, 'style', style)
        self.poll()
        self.view_commit.sync_commit_state()
        if subscriber.is_alive:
            self.view_status.lockout_alert(False, subscriber.broadcast_missing)
        else:
            self.view_status.alert_subscriber_crashed()
            self.view_status.winfo_toplevel().destroy()
            return
        self.timer = self.view_status.after(1000, self.update_status_panel)


# End
