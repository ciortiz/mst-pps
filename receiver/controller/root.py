"""
Controller for the root window and menubar.
"""

from pathlib import Path
from tkinter import messagebox

from shared.dialogs import show_help


class RootController:
    """Controller for the root `tkinter` window."""
    def __init__(self, view_root, controller_commit, controller_plot):
        """
        Args
        ----
        view_root (receiver.view.root.RootView):
            View responsible for creating the root and menubar interfaces.
        controller_commit (receiver.controller.commit.CommitController):
            Controller for serialising resets, commits and shutdown.
        controller_plot (receiver.controller.plot.PlotController):
            Controller for the displayed time window.
        """
        self.view_root = view_root
        self.controller_commit = controller_commit

        self.view_root.file.add_command(
                label = 'Exit',
                command = self.exit
        )
        self.view_root.view_menu.add_command(
                label = 'Zoom', command = controller_plot.zoom
        )
        self.view_root.tools.add_command(
                label = 'Reset Generator',
                command = self.reset
        )
        self.view_root.help_menu.add_command(
                label = 'Guide',
                command = self.help
        )

        self.view_root.protocol('WM_DELETE_WINDOW', self.x_to_close)

    def exit(self):
        """Request zero demand before terminating the interface."""
        self.controller_commit.shutdown()

    def reset(self):
        """Replace the instrument demand with zero waveforms."""
        self.controller_commit.reset()

    def help(self):
        """Display the signal receiver operator guide."""
        guide = Path(__file__).resolve().parents[1] / 'README.md'
        return show_help(self.view_root, guide)

    def x_to_close(self):
        """Prompt the user to close the receiver application."""
        if messagebox.askyesno('Quit', 'Close the application?'):
            self.exit()


# End
