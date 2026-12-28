"""View for the root window and menubar."""

from tkinter import Toplevel

from shared.cosmetics import Button, Frame, Label
from shared.dialogs import grab_when_visible
from shared.root import ApplicationRoot


class RootView(ApplicationRoot):
    """Root `tkinter` window."""
    def __init__(self):
        super().__init__('PPS Signal Receiver')
        self.tools = self.add_menu('Tools')
        self.help_menu = self.add_menu('Help')

    def confirm_forced_exit(self, reason):
        """Require an explicit choice before abandoning shutdown work."""
        dialog = Toplevel(self)
        dialog.title('Shutdown incomplete')
        dialog.transient(self)
        dialog.resizable(False, False)
        panel = Frame(dialog, style = 'Primary.TFrame', row = 0, column = 0)
        Label(
                panel, text = reason,
                style = 'Primary.TLabel', wraplength = 390,
                row = 0, column = 0, columnspan = 2, padx = 20, pady = 16
        )
        force = False

        def quit_anyway():
            nonlocal force
            force = True
            dialog.destroy()

        Button(
                panel, text = 'Cancel', command = dialog.destroy,
                style = 'Solid.Primary.TButton',
                row = 1, column = 0, pady = (0, 14)
        )
        Button(
                panel, text = 'Quit anyway', command = quit_anyway,
                style = 'Outlined.Danger.TButton',
                row = 1, column = 1, pady = (0, 14)
        )
        dialog.bind('<Escape>', lambda event: dialog.destroy())
        grab_when_visible(dialog)
        dialog.wait_window()
        return force


# End
