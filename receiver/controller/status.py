"""
Controller for the machine-status display.
"""


class StatusController:
    """Controller for the dynamic machine-status display."""
    def __init__(self, view_status, model_status):
        """
        Args
        ----
        view_status (shared.status.StatusView):
            View responsible for creating the machine-status interface.
        model_status (receiver.model.status.StatusModel):
            Model responsible for processing data and logic involved with
            the dynamic-status display.
        """
        self.view_status = view_status
        self.model_status = model_status

    def update_status_panel(
            self,
            shot_number,
            machine_state,
            lockout_bool,
            broadcast_missing
    ):
        """
        Update the machine-status panel with new PLC data and raise alerts
        if necessary.

        Args
        ----
        shot_number (int):
            Shot number, in MST syntax.
        machine_state (str):
            State of the MST machine (e.g., charging, idle, etc.).
        lockout_bool (bool):
            Flag denoting whether the machine state is within the lockout
            period.
        broadcast_missing (bool):
            True once the subscriber has missed three consecutive polls.
        """
        if not self.model_status.get_subscriber_status():
            self.view_status.alert_subscriber_crashed()
            return

        self.view_status.update_dynamic_labels(shot_number, machine_state)
        self.view_status.lockout_alert(lockout_bool, broadcast_missing)


# End
