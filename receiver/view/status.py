"""
View for the machine-status display.
"""

from tkinter import messagebox

from shared.cosmetics import (
        Frame,
        Label,
        LabelFrame
)
from shared.utils import configure_widget, RunOnce


class StatusView(LabelFrame):
    """Interface for the dynamic machine-status display."""
    def __init__(self, master, **kwargs):
        """
        Create the interface for the dynamic status display.

        Args
        ----
        master (tkinter.Widget):
            Parent widget shared among the status, plot and commit
            interfaces.
        **kwargs:
            Additional keyword arguments inherited from the superclass
            `shared.cosmetics.LabelFrame`.
        """
        super().__init__(master=master, **kwargs)

        self.frame_shot_number = Frame(
                master = self, style = 'Secondary.TFrame',
                row = 0, column = 0, padx = (10, 20), pady = 5
        )
        self.label_shot_number = Label(
                master = self.frame_shot_number,
                text = 'Shot number:',
                style = 'Secondary.TLabel',
                row = 0, column = 0, padx = (0, 3)
        )
        self.label_dynamic_shot_number = Label(
                master = self.frame_shot_number,
                text = '--',
                style = 'Secondary.Dynamic.TLabel',
                anchor = 'w',
                width = 10,
                row = 0, column = 1, padx = (3, 0)
        )

        self.frame_machine_state = Frame(
                master = self, style = 'Secondary.TFrame',
                row = 0, column = 1, padx = (20, 10), pady = 5
        )
        self.label_machine_state = Label(
                master = self.frame_machine_state,
                text = 'State:',
                style = 'Secondary.TLabel',
                row = 0, column = 0, padx = (0, 3)
        )
        self.label_dynamic_machine_state = Label(
                master = self.frame_machine_state,
                text = '--',
                style = 'Secondary.Dynamic.TLabel',
                anchor = 'w',
                width = 24,
                row = 0, column = 1, padx = (3, 0)
        )

    def _configure_state_label(self, in_lockout):
        """
        Configure the style of the dynamic machine-state label based on
        whether the machine is within the charge-state lockout period.

        Args
        ----
        in_lockout (bool):
            Flag denoting whether the machine state is within the lockout
            period.
        """
        lighting = 'Danger' if in_lockout else 'Dynamic'
        configure_widget(
                widget = self.label_dynamic_machine_state,
                attribute = 'style',
                new_value = 'Secondary.' + lighting + '.TLabel'
        )

    @RunOnce
    def _alert_no_multicast(self):
        """Notify the user that the PLC-LabVIEW multicast is missing."""
        messagebox.showerror(
                'Error -- Multicast Missing',
                'Unable to retrieve PLC data. Ensure that the operator-'
                'LabVIEW program and local multicast access on Eos are'
                ' running so that messages are pushed.\n\nWaveforms cannot'
                ' be committed until the multicast is recovered.'
        )

    def lockout_alert(self, lockout_bool, message_received):
        """
        Define cosmetic procedures for the status panel that follow when
        un/locking the main interface.

        Args
        ----
        lockout_bool (bool):
            Flag denoting whether the machine state is within the lockout
            period.
        message_received (bool):
            Flag denoting whether messages are being received from the
            PLC-LabVIEW multicast.
        """
        self._configure_state_label(lockout_bool)

        if not message_received:
            self._alert_no_multicast()
        else:
            # Reset flag so the method can run again on a separate issue
            StatusView._alert_no_multicast.reset(self)

    def alert_subscriber_crashed(self):
        """Notify the user that the subscriber has unexpectedly closed."""
        messagebox.showerror(
                'Fatal Error -- Subscriber Crashed',
                'The subscriber to the PLC-LabVIEW multicast has'
                ' unexpectedly closed and cannot be automatically'
                ' recovered, and so the program will now be terminated.'
        )

    def update_dynamic_labels(self, shot_number, machine_state):
        """
        Update dynamic labels of the status panel with new PLC data.

        Args
        ----
        shot_number (int):
            Shot number, in MST syntax.
        machine_state (str):
            State of the MST machine (e.g., charging, idle, etc.).
        """
        configure_widget(
                widget = self.label_dynamic_shot_number,
                attribute = 'text',
                new_value = shot_number
        )
        configure_widget(
                widget = self.label_dynamic_machine_state,
                attribute = 'text',
                new_value = machine_state
        )


# End
