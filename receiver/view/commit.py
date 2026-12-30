"""
View for the commit interface.
"""

from shared.cosmetics import Button, Frame, Label, Progressbar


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
                self, style = 'Primary.TFrame', row = 0, column = 0,
                pady = 8
        )
        self.light = Progressbar(
                self.frame_progress, style = 'Success.TProgressbar',
                maximum = 1, row = 0, column = 0, padx = 6
        )
        self.light.configure(length = self.light.winfo_reqheight())
        self.label_progress = Label(
                self.frame_progress, style = 'Primary.Important.TLabel',
                row = 0, column = 1
        )
        self.button_commit = Button(
                self, text = 'Commit', style = 'Success.TButton',
                state = 'disabled', row = 0, column = 1, pady = 8
        )
        self.status = self.timer = None
        self.bind('<Destroy>', self.stop_light)
        self.configure_commit_panel('waiting')

    def stop_light(self, event = None):
        """Cancel the previous blink before switching states."""
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None

    def illuminate(self, delay, on = True):
        """Alternate between a full and empty bar each half-period in ms."""
        self.light.configure(value = int(on))
        if delay:
            self.timer = self.after(delay, self.illuminate, delay, not on)

    def _configure_progress_widgets(self, commit_status):
        """Keep the light and its text in sync across repeated PLC polls."""
        if self.status == commit_status:
            return
        self.status = commit_status
        self.stop_light()
        legend = {
                'waiting': ('Success', 0, 'Awaiting data...'),
                'failed': ('Locked', 0, 'Demand unconfirmed.'),
                'locked': ('Locked', 0, 'Commit locked.'),
                'ready': ('Warning', 600, 'Waveforms available.'),
                'uploading': ('Success', 150, 'Uploading waveforms...'),
                'done': ('Success', 0, 'Upload complete!')
        }
        color, delay, text = legend[commit_status]
        self.label_progress.configure(text = text)
        self.light.configure(style = f'{color}.TProgressbar')
        self.illuminate(delay, commit_status != 'waiting')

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
