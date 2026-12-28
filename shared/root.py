"""Common application window and menu controls."""

from tkinter import messagebox, Tk

from constants import ConstantsShared
from shared.config import TEST_MODE
from shared.cosmetics import Styler
from shared.dialogs import show_help


class ApplicationRoot(Tk):
    """Create a themed application window with File and View menus."""
    def __init__(self, title, color_palette=ConstantsShared.COLORS):
        super().__init__()
        self.wm_title(title + (' [TEST]' if TEST_MODE else ''))
        self.option_add('*tearOff', False)
        self.custom_theme = Styler(color_palette)
        self.menubar = self.custom_theme.menu(
                self, self.custom_theme.important_font
        )
        self.configure(
                background = color_palette['primary bg'], menu = self.menubar
        )
        self.file = self.add_menu('File')
        self.view_menu = self.add_menu('View')

    def add_menu(self, label):
        """Append a menu using the application font."""
        menu = self.custom_theme.menu(
                self.menubar, self.custom_theme.custom_default_font
        )
        self.menubar.add_cascade(label = label, menu = menu)
        return menu


class ApplicationController:
    """Bind commands common to both root windows."""
    def __init__(self, view_root, controller_plot, guide):
        """
        Args
        ----
        view_root (ApplicationRoot):
            Root window containing the application menus.
        controller_plot (PlotController):
            Controller for the displayed time window.
        guide (pathlib.Path):
            This application's operator guide.
        """
        self.view_root = view_root
        self.guide = guide
        view_root.file.add_command(label = 'Exit', command = self.exit)
        view_root.view_menu.add_command(
                label = 'Zoom', command = controller_plot.zoom
        )
        view_root.help_menu.add_command(label = 'Guide', command = self.help)
        view_root.protocol('WM_DELETE_WINDOW', self.x_to_close)

    def help(self):
        """Display the operator guide."""
        return show_help(self.view_root, self.guide)

    def exit(self):
        """Close the application."""
        self.view_root.destroy()

    def x_to_close(self):
        """Prompt before closing the application."""
        if messagebox.askyesno('Quit', 'Close the application?'):
            self.exit()


# End
