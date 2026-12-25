"""View for the generator menubar."""

from pathlib import Path
import tkinter as tk

from generator.view.commit import FactsSheet
from generator.view.plot import PlotType, ZoomControls
from shared import cosmetics
from shared.dialogs import show_help


class MenuBar:
    """Root-window menubar."""
    def __init__(self, view):
        """
        Create the interface for the front-panel menubar.

        Args
        ----
        view (generator.view.main.View):
            Instance of the signal generator interface.
        """
        self.view = view

        view.root.option_add('*tearOff', False)
        self.menubar = view.cosmetics.menu(
                view.root, view.cosmetics.important_font
        )
        view.root.config(menu = self.menubar)

        self.init_file(view.cosmetics)
        self.init_view(view.cosmetics)
        self.init_operate(view.cosmetics)

        self.help_menu = view.cosmetics.menu(
                self.menubar, view.cosmetics.custom_default_font
        )
        self.help_menu.add_command(label = 'Guide', command = self.help)
        self.help_menu.add_command(
                label = 'Hardware info', command = self.hardware_info
        )
        self.menubar.add_cascade(label = 'Help', menu = self.help_menu)

    def hardware_info(self):
        """Display the hardware facts sheet in a separate window."""
        root = self.view.root
        if 'hardware' in root.children:
            root.children['hardware'].lift()
            return
        window = tk.Toplevel(root, name = 'hardware')
        window.transient(root)
        window.title('Hardware info')
        window.resizable(False, False)
        panel = cosmetics.Frame(
                window, style = 'Border.Secondary.TFrame',
                row = 0, column = 0, padx = 8, pady = 8
        )
        FactsSheet(self.view.constants, panel)

    def init_file(self, styler):
        """
        Initialise the 'File' cascade.

        Args
        ----
        styler (cosmetics.Styler):
            Instance of the custom `ttk.Style` class.
        """
        self.file = styler.menu(self.menubar, styler.custom_default_font)

        self.file.add_command(label = 'Load')
        self.file.add_command(label = 'Save')
        self.file.add_command(label = 'Exit', command = self.exit)

        # Add 'File' cascade
        self.menubar.add_cascade(label = 'File', menu = self.file)

    def init_view(self, styler):
        """
        Initialise the 'View' cascade.

        Args
        ----
        styler (cosmetics.Styler):
            Instance of the custom `ttk.Style` class.
        """
        self.view_menu = styler.menu(self.menubar, styler.custom_default_font)

        # Show / hide
        self.show_hide = styler.menu(self.view_menu, styler.custom_default_font)

        self.var_BT_plot = tk.BooleanVar(value = True)
        self.show_hide.add_checkbutton(
                label = 'BT plot',
                variable = self.var_BT_plot,
                onvalue = True,
                offvalue = False,
                command = self.toggle_BT
        )
        self.var_BP_plot = tk.BooleanVar(value = True)
        self.show_hide.add_checkbutton(
                label = 'BP plot',
                variable = self.var_BP_plot,
                onvalue = True,
                offvalue = False,
                command = self.toggle_BP
        )
        self.show_hide.add_separator()
        self.var_templates_notebook = tk.BooleanVar(value = True)
        self.show_hide.add_checkbutton(
                label = 'Templates notebook',
                variable = self.var_templates_notebook,
                onvalue = True,
                offvalue = False,
                command = self.toggle_templates_notebook
        )

        self.view_menu.add_cascade(label = 'Show/hide', menu = self.show_hide)

        # Zoom
        self.view_menu.add_command(label = 'Zoom', command = self.zoom_plot)

        # Add 'View' cascade
        self.menubar.add_cascade(label = 'View', menu = self.view_menu)

    def init_operate(self, styler):
        """
        Initialise the 'Operate' cascade.

        Args
        ----
        styler (cosmetics.Styler):
            Instance of the custom `ttk.Style` class.
        """
        self.operate = styler.menu(
                self.menubar, styler.custom_default_font
        )

        self.operate.add_command(label = 'Arithmetic')
        self.operate.add_command(
                label = 'Zero waveforms'
        )

        # Add 'Operate' cascade
        self.menubar.add_cascade(label = 'Operate', menu = self.operate)

    ### 'File' ###

    def exit(self):
        """Terminate the `tkinter` application without warning."""
        self.view.destroy()

    ### 'View' ###

    def toggle_BT(self):
        """
        Show or hide the BT sub-plot. If hidden, then disable the
        menu item for hiding the BP sub-plot (prevent both from being
        hidden).
        """
        flag = self.var_BT_plot.get()

        self.view.magnetics_plot.show_plot[PlotType.bt_wave] = flag
        self.show_hide.entryconfigure(
                index = 1, label = 'BP plot',
                state = 'normal' if flag else 'disabled'
        )

        self.view.magnetics_plot.update_plot()

    def toggle_BP(self):
        """
        Show or hide the BP sub-plot. If hidden, then disable the
        menu item for hiding the BT sub-plot (prevent both from being
        hidden).
        """
        flag = self.var_BP_plot.get()

        self.view.magnetics_plot.show_plot[PlotType.bp_wave] = flag
        self.show_hide.entryconfigure(
                index = 0, label = 'BT plot',
                state = 'normal' if flag else 'disabled'
        )

        self.view.magnetics_plot.update_plot()

    def toggle_templates_notebook(self):
        """Show or hide the front-panel waveform-templates notebook."""
        if self.var_templates_notebook.get():
            self.view.notebook_waveforms.grid()
        else:
            self.view.notebook_waveforms.grid_remove()

    def zoom_plot(self):
        """Zoom in on a particular time window on both fields' plots."""
        ZoomControls(self.view, self.view.magnetics_plot)

    ### 'Help' ###

    def help(self):
        """Display the signal generator operator guide."""
        guide = Path(__file__).resolve().parents[1] / 'README.md'
        return show_help(self.view.root, guide)


# End
