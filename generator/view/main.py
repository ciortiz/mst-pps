"""Main view -- initialises the full generator UI."""

import matplotlib as mpl

from constants import ConstantsGenerator
from . import plot
from .commit import (
        ButtonPanel, CommitView, FieldEntries, MagnetisingView
)
from .rfp import RFP
from .root import RootView
from .tokamak import Tokamak
from shared import cosmetics
from shared.status import StatusView


class View:
    """Canonical view for the generator application."""
    def __init__(self):
        """Initialise the root window and global widget styles."""
        self.constants = ConstantsGenerator
        self.view_root = RootView()
        self.cosmetics = self.view_root.custom_theme
        mpl.rcParams.update(self.constants.MPL_PARAMS)
        mpl.rcParams.update({
                'font.size': 15, 'axes.labelsize': 15, 'axes.titlesize': 15
        })

    def populate(self, model):
        """Populate the interface from the initial model state."""
        self.model = model
        self.init_root()
        self.init_states()
        self.set_grid_weights()
        root = self.view_root
        root.update_idletasks()
        width = min(root.winfo_reqwidth() + 50, root.winfo_screenwidth())
        height = min(
                root.winfo_reqheight() + 80, root.winfo_screenheight() - 70
        )
        root.geometry(f'{width}x{height}')

    def mainloop(self):
        """Commence the `tkinter` main thread."""
        self.view_root.mainloop()

    def init_controls(self):
        """Place the editor between the templates and Commit."""
        separator_gap = 24
        panel = cosmetics.Frame(
                self.frame_right, style = 'Primary.TFrame',
                row = 2, column = 0, padx = 10, sticky = 'ew'
        )
        panel.grid_columnconfigure(0, weight = 1)
        self.magnetising = MagnetisingView(panel, self.cosmetics)
        self.frame_field_entries = cosmetics.Frame(
                panel, style = 'Primary.TFrame',
                row = 1, column = 0, pady = 2, sticky = 'ew'
        )
        self.label_notice = cosmetics.Notice(
                panel, text = '', style = 'Primary.Warning.TLabel',
                anchor = 'center', justify = 'center', padx = 5,
                wraplength = 360,
                row = 2, column = 0, sticky = 'we'
        )
        self.frame_button_panel = cosmetics.Frame(
                panel, style = 'Primary.TFrame',
                row = 3, column = 0, padx = 5, pady = (2, separator_gap)
        )
        self.commit_separator = cosmetics.Separator(
                self.frame_right, orient = 'horizontal',
                style = 'Secondary.Horizontal.TSeparator',
                row = 3, column = 0, padx = 10, sticky = 'ew'
        )
        self.frame_commit_panel = cosmetics.Frame(
                self.frame_right, style = 'Primary.TFrame',
                row = 4, column = 0, padx = 10, pady = (separator_gap, 10),
                sticky = 'n'
        )

        # Template-waveforms notebook
        self.notebook_waveforms = cosmetics.Notebook(
                self.frame_right, style = 'Secondary.TNotebook',
                row = 1, column = 0, padx = 10, pady = 5, sticky = 'new'
        )
        self.frame_RFP = cosmetics.Frame(
                self.notebook_waveforms, style = 'Secondary.TFrame',
                row = 0, column = 0, sticky = 'nswe'
        )
        self.frame_tokamak = cosmetics.Frame(
                self.notebook_waveforms, style = 'Secondary.TFrame',
                row = 0, column = 0, sticky = 'nswe'
        )
        tabs = [
                (self.frame_RFP, 'RFP'),
                (self.frame_tokamak, 'Tokamak')
        ]
        for frame, text in tabs:
            self.notebook_waveforms.add(frame, text = text)

    def init_root(self):
        """Populate the root window with `tkinter` widgets."""
        ### Containers ###
        self.frame_root = cosmetics.Frame(
                self.view_root, style = 'Primary.TFrame',
                row = 0, column = 0, sticky = 'nsew'
        )
        self.frame_left = cosmetics.Frame(
                self.frame_root, style = 'Primary.TFrame',
                row = 0, column = 0, sticky = 'nsew'
        )
        self.frame_right = cosmetics.Frame(
                self.frame_root, style = 'Primary.TFrame',
                row = 0, column = 1, sticky = 'nsew'
        )

        self.view_status = StatusView(
                self.frame_left, text = 'MST Status',
                labelanchor = 'nw', style = 'Secondary.TLabelframe',
                row = 0, column = 0, padx = 10, pady = (10, 5),
                sticky = 'we'
        )

        for column in (0, 1):
            self.view_status.grid_columnconfigure(
                    column, weight = 3
            )

        self.frame_magnetics_plot = cosmetics.Frame(
                self.frame_left, style = 'Secondary.TFrame',
                row = 1, column = 0, padx = 10, pady = (5, 10),
                sticky = 'nswe'
        )

        self.init_controls()

        ### Populators ###
        self.view_plot = plot.PlotView(
                self, self.frame_magnetics_plot
        )
        self.view_commit = CommitView(
                self, self.frame_commit_panel
        )
        self.button_panel = ButtonPanel(
                self, self.frame_button_panel
        )
        self.RFP_page = RFP(
                self, self.frame_RFP
        )
        self.tokamak_page = Tokamak(
                self, self.frame_tokamak
        )

    def init_states(self):
        """Initialise the plot, field entries and machine status."""
        self.view_plot.update_plot()  # create first draw of plots

        self.field_entries = FieldEntries(
                self, self.frame_field_entries
        )

    def set_grid_weights(self):
        """Set `grid` weights to specified cells of the root window."""
        frames = (self.view_root, self.frame_root, self.frame_magnetics_plot)
        for frame in frames:
            frame.grid_rowconfigure(0, weight = 1)
            frame.grid_columnconfigure(0, weight = 1)
        for frame in (self.frame_left, self.frame_right):
            frame.grid_columnconfigure(0, weight = 1)
        self.frame_left.grid_rowconfigure(1, weight = 1)
        self.frame_right.grid_rowconfigure(4, weight = 1)

    def destroy(self):
        """End the `tkinter` graphical interface."""
        self.view_root.destroy()


# End
