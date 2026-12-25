"""
Controller for the machine-status display.
"""


class StatusController:
    """Controller for the dynamic machine-status display."""
    def __init__(self, view_status, model_status):
        """
        Args
        ----
        view_status (receiver.view.status.StatusView):
            View responsible for creating the machine-status interface.
        model_status (receiver.model.status.StatusModel):
            Model responsible for processing data and logic involved with
            the dynamic-status display.
        """
        self.view_status = view_status
        self.model_status = model_status

    def update_status_panel(
            self,
            controller_root,
            shot_number,
            machine_state,
            lockout_bool,
            message_bool
    ):
        """
        Update the machine-status panel with new PLC data and raise alerts
        if necessary.

        Args
        ----
        controller_root (receiver.controller.root.RootController):
            Controller responsible for defining user interaction with the
            root window.
        shot_number (int):
            Shot number, in MST syntax.
        machine_state (str):
            State of the MST machine (e.g., charging, idle, etc.).
        lockout_bool (bool):
            Flag denoting whether the machine state is within the lockout
            period.
        message_bool (bool):
            Flag denoting whether messages are being received from the
            PLC-LabVIEW multicast.
        """
        # First, check if the subscriber is alive; if not, then crash the app
        if not self.model_status.get_subscriber_status():
            self.view_status.alert_subscriber_crashed()
            controller_root.exit()
            return

        self.view_status.update_dynamic_labels(shot_number, machine_state)
        self.view_status.lockout_alert(lockout_bool, message_bool)


# End
