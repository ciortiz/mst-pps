"""Controller for the root window and menubar."""

from pathlib import Path

from shared.root import ApplicationController


class RootController(ApplicationController):
    """Controller for the root `tkinter` window."""
    def __init__(self, view_root, controller_commit, controller_plot):
        guide = Path(__file__).resolve().parents[1] / 'README.md'
        super().__init__(view_root, controller_plot, guide)
        self.controller_commit = controller_commit
        view_root.tools.add_command(
                label = 'Reset Generator', state = 'disabled',
                command = self.reset
        )
        view_root.tools.configure(postcommand = self.update_tools)

    def update_tools(self):
        """Reflect lockout and programming activity before opening Tools."""
        state = 'normal' if self.controller_commit.can_reset() else 'disabled'
        self.view_root.tools.entryconfigure('Reset Generator', state = state)

    def exit(self):
        """Request zero demand before terminating the interface."""
        self.controller_commit.shutdown()

    def reset(self):
        """Replace the instrument demand with zero waveforms."""
        self.controller_commit.reset()

    def x_to_close(self):
        """Avoid a second prompt if shutdown needs explicit confirmation."""
        if (self.controller_commit.closing
                or not self.controller_commit.listener_available()):
            self.exit()
        else:
            super().x_to_close()


# End
