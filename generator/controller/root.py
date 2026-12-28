"""Controller for the root window and menubar."""

from pathlib import Path

from shared.root import ApplicationController


class RootController(ApplicationController):
    """Controller for the root `tkinter` window."""
    def __init__(self, view_root, notebook, controller_plot):
        guide = Path(__file__).resolve().parents[1] / 'README.md'
        super().__init__(view_root, controller_plot, guide)
        self.notebook = notebook
        self.controller_plot = controller_plot
        view_root.help_menu.add_command(
                label = 'Hardware info', command = view_root.hardware_info
        )
        view_root.show_hide.add_checkbutton(
                label = 'BT plot', variable = view_root.var_BT_plot,
                command = self.update_plots
        )
        view_root.show_hide.add_checkbutton(
                label = 'BP plot', variable = view_root.var_BP_plot,
                command = self.update_plots
        )
        view_root.show_hide.add_separator()
        view_root.show_hide.add_checkbutton(
                label = 'Templates notebook',
                variable = view_root.var_templates_notebook,
                command = self.toggle_templates_notebook
        )

    def update_plots(self):
        """Keep at least one plot visible."""
        root = self.view_root
        bt, bp = root.var_BT_plot.get(), root.var_BP_plot.get()
        for label, other in (('BT plot', bp), ('BP plot', bt)):
            root.show_hide.entryconfigure(
                    label, state = 'normal' if other else 'disabled'
            )
        self.controller_plot.show_fields(bt, bp)

    def toggle_templates_notebook(self):
        """Show or hide the templates notebook."""
        if self.view_root.var_templates_notebook.get():
            self.notebook.grid()
        else:
            self.notebook.grid_remove()


# End
