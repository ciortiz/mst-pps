"""View for the root window and menubar."""

from tkinter import BooleanVar, Toplevel

from constants import ConstantsGenerator
from .commit import FactsSheet
from shared import cosmetics
from shared.root import ApplicationRoot


class RootView(ApplicationRoot):
    """Root `tkinter` window."""
    def __init__(self):
        super().__init__('PPS Signal Generator')
        self.load = self.custom_theme.menu(
                self.file, self.custom_theme.custom_default_font
        )
        self.file.add_cascade(label = 'Load', menu = self.load)
        self.load.add_command(label = 'Local')
        self.load.add_command(label = 'MDSplus')
        self.file.add_command(label = 'Save')
        self.show_hide = self.custom_theme.menu(
                self.view_menu, self.custom_theme.custom_default_font
        )
        self.view_menu.add_cascade(label = 'Show/hide', menu = self.show_hide)
        self.var_BT_plot = BooleanVar(self, value = True)
        self.var_BP_plot = BooleanVar(self, value = True)
        self.var_templates_notebook = BooleanVar(self, value = True)

        self.operate = self.add_menu('Operate')
        self.operate.add_command(label = 'Arithmetic')
        self.operate.add_command(label = 'Zero waveforms')
        self.help_menu = self.add_menu('Help')

    def hardware_info(self):
        """Display the hardware facts sheet in a separate window."""
        if 'hardware' in self.children:
            self.children['hardware'].lift()
            return
        window = Toplevel(self, name = 'hardware')
        window.transient(self)
        window.title('Hardware info')
        window.resizable(False, False)
        panel = cosmetics.Frame(
                window, style = 'Border.Secondary.TFrame',
                row = 0, column = 0, padx = 8, pady = 8
        )
        FactsSheet(ConstantsGenerator, panel)


# End
