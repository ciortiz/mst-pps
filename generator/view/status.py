"""View for the machine-status display."""

from tkinter import messagebox

from shared import cosmetics
from shared.utils import RunOnce


class StatusView:
    """Dynamic display of the machine status as reported by the PLC."""
    def __init__(self, view, master):
        """
        Initialise the interface for the dynamic status display.

        Args
        ----
        view (generator.view.main.View):
            Instance of the signal generator interface.
        master (tkinter.Widget):
            Parent widget.
        """
        self.view = view
        self.subscriber = view.model.subscriber
        self.master = master

        # Shot number
        self.frame_shot_number = cosmetics.Frame(
                master, style = 'Secondary.TFrame',
                row = 0, column = 0, padx = (10, 20), pady = 5
        )
        self.label_shot_number = cosmetics.Label(
                self.frame_shot_number,
                text = 'Shot number:',
                style = 'Secondary.TLabel',
                row = 0, column = 0, padx = (0, 3)
        )
        self.label_dynamic_shot_number = cosmetics.Label(
                self.frame_shot_number,
                text = self.subscriber.shot_number,
                style = 'Secondary.Dynamic.TLabel',
                anchor = 'w',
                width = 10,
                row = 0, column = 1, padx = (3, 0)
        )

        # Machine state
        self.frame_machine_state = cosmetics.Frame(
                master, style = 'Secondary.TFrame',
                row = 0, column = 1, padx = (20, 10), pady = 5
        )
        self.label_machine_state = cosmetics.Label(
                self.frame_machine_state,
                text = 'State:',
                style = 'Secondary.TLabel',
                row = 0, column = 0, padx = (0, 3)
        )
        self.label_dynamic_machine_state = cosmetics.Label(
                self.frame_machine_state,
                text = self.subscriber.state,
                style = 'Secondary.Dynamic.TLabel',
                anchor = 'w',
                width = 24,
                row = 0, column = 1, padx = (3, 0)
        )

    @RunOnce
    def notify_no_message(self):
        """Inform the user that no message was pulled."""
        messagebox.showerror(
                'Error -- PLC-LabVIEW Broadcast is Missing',
                'No message was pulled from the local broadcast of PLC'
                ' data. Ensure that the local broadcast on Eos and the'
                ' operator-LabVIEW program are properly running so that'
                ' the message is pushed. Seek help from hackers if needed.'
                '\n\nThe waveform-committing mechanism will remain locked'
                ' until the broadcast is recovered.'
        )

    def _config_labels(self, label, text):
        """
        Helper method to configure the labels for the MST status based on
        the real-time incoming PLC data.

        Args
        ----
        label (tkinter.ttk.Label):
            One of the MST-status label widgets.
        text (str):
            Text content that is to populate the label widget.
        """
        if label['text'] != text:
            label['text'] = text

    def _config_commit(self, feature, change):
        """
        Helper method to configure the 'Commit' button based on the status
        of the operator-LabVIEW program.

        Args
        ----
        feature (str):
            Attribute of the `tkinter` 'Commit' button that is being
            configured.
        change (str):
            Status change of the feature of the 'Commit' button that is
            being adjusted.
        """
        if self.view.commit_panel.button_commit[feature] != change:
            self.view.commit_panel.button_commit[feature] = change


# End
