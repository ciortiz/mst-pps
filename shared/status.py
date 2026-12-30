"""
View for the machine-status display.
"""

from tkinter import messagebox

from .cosmetics import (
        Frame,
        Label,
        LabelFrame
)
from .utils import configure_widget, RunOnce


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
        missing = self.label_dynamic_machine_state['text'] == '--'
        lighting = 'Danger' if in_lockout or missing else 'Dynamic'
        configure_widget(
                widget = self.label_dynamic_machine_state,
                attribute = 'style',
                new_value = 'Secondary.' + lighting + '.TLabel'
        )

    @RunOnce
    def _alert_no_multicast(self):
        """Notify the user that the PLC-LabVIEW multicast is missing."""
        messagebox.showerror(
                'PLC broadcast unavailable',
                'No PLC data received. Check the LabVIEW listener and '
                'network connection. Commit is locked until data resume.'
        )

    def lockout_alert(self, lockout_bool, broadcast_missing):
        """
        Define cosmetic procedures for the status panel that follow when
        un/locking the main interface.

        Args
        ----
        lockout_bool (bool):
            Flag denoting whether the machine state is within the lockout
            period.
        broadcast_missing (bool):
            True once the subscriber has missed three consecutive polls.
        """
        self._configure_state_label(lockout_bool)

        if broadcast_missing:
            self._alert_no_multicast()
        else:
            # Reset flag so the method can run again on a separate issue
            StatusView._alert_no_multicast.reset(self)

    @RunOnce
    def alert_subscriber_crashed(self):
        """Notify the user that the subscriber has unexpectedly closed."""
        messagebox.showerror(
                'PLC subscriber stopped',
                'The PLC subscriber stopped unexpectedly. Restart the '
                'application to reconnect.'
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
        style = 'Danger' if shot_number == '--' else 'Dynamic'
        configure_widget(
                self.label_dynamic_shot_number, 'style',
                f'Secondary.{style}.TLabel'
        )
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
