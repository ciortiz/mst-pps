"""
View for the commit interface.
"""

from shared.cosmetics import (
        Button,
        Frame,
        Label,
        Progressbar
)
from shared.utils import configure_widget


class CommitView(Frame):
    """Interface for committing waveforms to the function generator."""
    def __init__(self, master, **kwargs):
        """
        Create the interface for committing waveforms.

        Args
        ----
        master (tkinter.Widget):
            Parent widget shared among the status, plot and commit
            interfaces.
        **kwargs:
            Additional keyword arguments inherited from the superclass
            `shared.cosmetics.Frame`.
        """
        super().__init__(master=master, **kwargs)

        self.frame_progress = Frame(
                master = self, style = 'Primary.TFrame',
                row = 0, column = 0, padx = (40, 10), pady = 5,
                sticky = 'w'
        )
        self.label_progress = Label(
                master = self.frame_progress,
                text = 'Awaiting data...',
                style = 'Primary.Important.TLabel',
                anchor = 'center',
                width = 25,
                row = 0, column = 0, pady = (0, 3)
        )
        self.progressbar_progress = Progressbar(
                master = self.frame_progress,
                style = 'Success.TProgressbar',
                orient = 'horizontal',
                mode = 'determinate',
                length = 140,
                row = 1, column = 0, padx = 20, pady = (3, 0), sticky = 'ew'
        )

        self.button_commit = Button(
                master = self,
                text = 'Commit',
                style = 'Success.TButton',
                state = 'disabled',
                row = 0, column = 1, padx = (10, 40), pady = 5,
                sticky = 'e'
        )

    def _configure_progress_widgets(self, commit_status):
        """
        Configure the style of the progress bar and the text displayed by
        the associated label based on the state of the commit mechanism.

        Args
        ----
        commit_status (str):
            Operational state of the commit mechanism.
        """
        legend = {
                'waiting': (
                        'Success.TProgressbar',
                        'Awaiting data...'
                ),
                'failed': (
                        'Locked.TProgressbar',
                        'Demand unconfirmed.'
                ),
                'locked': (
                        'Locked.TProgressbar',
                        'Commit locked.'
                ),
                'ready': (
                        'Warning.TProgressbar',
                        'Waveforms available.'
                ),
                'uploading': (
                        'Success.TProgressbar',
                        'Uploading waveforms...'
                ),
                'done': (
                        'Success.TProgressbar',
                        'Upload complete!'
                )
        }
        style, text = legend[commit_status]
        configure_widget(
                widget = self.progressbar_progress,
                attribute = 'style',
                new_value = style
        )
        configure_widget(
                widget = self.label_progress,
                attribute = 'text',
                new_value = text
        )

        fill = 0 if commit_status in ('waiting', 'uploading') else 100
        configure_widget(
                widget = self.progressbar_progress,
                attribute = 'value',
                new_value = fill
        )
        uploading = commit_status == 'uploading'
        mode = 'indeterminate' if uploading else 'determinate'
        configure_widget(
                widget = self.progressbar_progress,
                attribute = 'mode',
                new_value = mode
        )

        if commit_status == 'uploading':
            self.progressbar_progress.start(interval = 5)

    def _configure_commit_button(self, commit_status):
        """
        Configure the operational state of the commit button based on the
        state of the commit mechanism.

        Args
        ----
        commit_status (str):
            Operational state of the commit mechanism.
        """
        disabled = commit_status != 'ready'
        if self.button_commit.instate(['disabled']) != disabled:
            state = 'disabled' if disabled else 'normal'
            self.button_commit.configure(state = state)

    def configure_commit_panel(self, commit_status):
        """
        Configure the interface based on the operational state of the
        commit mechanism.

        Args
        ----
        commit_status (str):
            Operational state of the commit mechanism.
        """
        self._configure_progress_widgets(commit_status=commit_status)
        self._configure_commit_button(commit_status=commit_status)

    def lock_unlock_commit(
            self,
            commit_status,
            in_lockout,
            message_received
    ):
        """
        Define the lockout procedure as it affects the commit interface.

        Args
        ----
        commit_status (str):
            Operational state of the commit mechanism.
        in_lockout (bool):
            `True` if within the lockout period and `False` if otherwise.
        message_received (bool):
            `True` if messages are being received from the PLC-LabVIEW
            multicast and `False` if otherwise.
        """
        if in_lockout or not message_received:
            self.configure_commit_panel(commit_status = 'locked')
        else:
            self.configure_commit_panel(commit_status=commit_status)


# End
