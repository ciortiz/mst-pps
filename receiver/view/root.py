"""
View for the root window and menubar.
"""

from tkinter import Tk

from constants import ConstantsShared
from shared.config import TEST_MODE
from shared.cosmetics import Styler


class RootView(Tk):
    """Root `tkinter` window."""
    def __init__(self, color_palette=ConstantsShared.COLORS):
        """
        Create the root interface with a menubar and instantiate the custom
        global widget styler.

        Args
        ----
        color_palette (dict):
            Color scheme for `tkinter` and `ttk` widgets.
        """
        super().__init__()
        self.wm_title('PPS Signal Receiver' + (' [TEST]' if TEST_MODE else ''))
        self.resizable(True, True)
        self.option_add('*tearOff', False)

        self.custom_theme = Styler(color_palette)
        self._init_menubar()

        self.configure(
                background = color_palette['primary bg'],
                menu = self.menubar
        )

    def _init_menubar(self):
        """Create the menubar interface."""
        self.menubar = self.custom_theme.menu(
                master = self,
                font = self.custom_theme.important_font
        )

        self.file = self.custom_theme.menu(
                master = self.menubar,
                font = self.custom_theme.custom_default_font
        )
        self.menubar.add_cascade(label = 'File', menu = self.file)

        self.view_menu = self.custom_theme.menu(
                master = self.menubar,
                font = self.custom_theme.custom_default_font
        )
        self.menubar.add_cascade(label = 'View', menu = self.view_menu)

        self.tools = self.custom_theme.menu(
                master = self.menubar,
                font = self.custom_theme.custom_default_font
        )
        self.menubar.add_cascade(label = 'Tools', menu = self.tools)

        self.help_menu = self.custom_theme.menu(
                master = self.menubar,
                font = self.custom_theme.custom_default_font
        )
        self.menubar.add_cascade(label = 'Help', menu = self.help_menu)


# End
