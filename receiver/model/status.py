"""
Model for the machine-status display.
"""

import logging

from constants import ConstantsReceiver


class StatusModel:
    """Model for the dynamic machine-status display."""
    def __init__(self, subscriber):
        """
        Args
        ----
        subscriber (shared.labview_listener.LabVIEWSubscriber):
            Instance of the subscriber to the PLC-LabVIEW multicast.
        """
        self.subscriber = subscriber

    def lockout_status(
            self,
            machine_state,
            lockout_time=ConstantsReceiver.LOCKOUT_TIME
    ):
        """
        Determine whether the machine is within the charge-state lockout
        period.

        Args
        ----
        machine_state (str):
            State of the MST machine (e.g., charging, idle, etc.).
        lockout_time (int):
            Charge-state countdown time by which the interface is to lock
            out and remain locked out until MST exits the charging state,
            in s.

        Returns
        -------
        bool:
            `True` if within the lockout period and `False` if otherwise.

        Notes
        -----
        The lockout time should be the average time for data to be sent to
            the function generator by a user commit plus an additional ~5-s
            buffer. This way the function generator is armed and ready at
            least ~5 s before a pulse, sufficiently before any power supply
            is triggered.
        """
        if 'CHARGING' in machine_state:
            try:
                # `machine_state` = 'CHARGING (xyz s)'; xyz is the t-minus
                t_minus = int(machine_state.split('(')[-1].rstrip(' s)'))
                return t_minus <= lockout_time
            except Exception:
                logging.critical(
                        'Failed to extract the charge-state countdown time'
                        f' from machine-state string "{machine_state}".'
                )
                raise
        return False

    def get_subscriber_status(self):
        """Fetch the bool denoting the status of the subscriber."""
        return self.subscriber.is_alive

    def get_message_status(self):
        """Fetch the bool denoting successful PLC-data interception."""
        return self.subscriber.message_received

    def get_shot_number(self):
        """Fetch the MST shot-number string."""
        return self.subscriber.shot_number

    def get_machine_state(self):
        """Fetch the MST machine-state string."""
        return self.subscriber.state


# End
