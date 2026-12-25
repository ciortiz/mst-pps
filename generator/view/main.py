"""Main view -- initialises the full generator UI."""

import tkinter as tk

import matplotlib as mpl

from constants import ConstantsGenerator
from generator.view import plot
from generator.view.commit import (
        ButtonPanel, CommitView, FieldEntries
)
from generator.view.menu import MenuBar
from generator.view.rfp import RFP
from generator.view.status import StatusView
from generator.view.tokamak import Tokamak
from shared import cosmetics
from shared.config import TEST_MODE


class View:
    """Canonical view for the generator application."""
    def __init__(self):
        """Initialise the root window and global widget styles."""
        self.root = tk.Tk()
        self.constants = ConstantsGenerator
        self.cosmetics = cosmetics.Styler(self.constants.COLORS)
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

    def mainloop(self):
        """Commence the `tkinter` main thread."""
        self.root.mainloop()

    def init_controls(self):
        """Place the editor between the templates and Commit."""
        separator_gap = 24
        panel = cosmetics.Frame(
                self.frame_right, style = 'Primary.TFrame',
                row = 2, column = 0, padx = 10, sticky = 'ew'
        )
        panel.grid_columnconfigure(0, weight = 1)
        self.frame_field_entries = cosmetics.Frame(
                panel, style = 'Primary.TFrame',
                row = 0, column = 0, pady = 2, sticky = 'ew'
        )
        self.label_notice = cosmetics.Label(
                panel, text = '', style = 'Primary.Warning.TLabel',
                anchor = 'center', justify = 'center', padx = 5,
                wraplength = 360,
                row = 1, column = 0, sticky = 'we'
        )
        self.frame_button_panel = cosmetics.Frame(
                panel, style = 'Primary.TFrame',
                row = 2, column = 0, padx = 5, pady = (2, separator_gap)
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
        self.root.wm_title(
                'PPS Signal Generator' + (' [TEST]' if TEST_MODE else '')
        )
        self.root.configure(bg = self.cosmetics.colors['primary bg'])
        self.root.resizable(True, True)

        ### Containers ###
        self.frame_root = cosmetics.Frame(
                self.root, style = 'Primary.TFrame',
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

        self.labelframe_machine_status = cosmetics.LabelFrame(
                self.frame_left, text = 'MST Status',
                labelanchor = 'nw', style = 'Secondary.TLabelframe',
                row = 0, column = 0, padx = 10, pady = (10, 5),
                sticky = 'we'
        )

        for column in (0, 1):
            self.labelframe_machine_status.grid_columnconfigure(
                    column, weight = 3
            )

        self.frame_magnetics_plot = cosmetics.Frame(
                self.frame_left, style = 'Secondary.TFrame',
                row = 1, column = 0, padx = 10, pady = (5, 10),
                sticky = 'nswe'
        )

        self.init_controls()

        ### Populators ###
        self.magnetics_plot = plot.PlotView(
                self, self.frame_magnetics_plot
        )
        self.commit_panel = CommitView(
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
        self.menubar = MenuBar(self)

    def init_states(self):
        """Initialise the plot, field entries and machine status."""
        self.magnetics_plot.update_plot()  # create first draw of plots

        self.field_entries = FieldEntries(
                self, self.frame_field_entries
        )
        self.status_display = StatusView(
                self, self.labelframe_machine_status
        )

    def set_grid_weights(self):
        """Set `grid` weights to specified cells of the root window."""
        for frame in (self.root, self.frame_root, self.frame_magnetics_plot):
            frame.grid_rowconfigure(0, weight = 1)
            frame.grid_columnconfigure(0, weight = 1)
        for frame in (self.frame_left, self.frame_right):
            frame.grid_columnconfigure(0, weight = 1)
        self.frame_left.grid_rowconfigure(1, weight = 1)
        self.frame_right.grid_rowconfigure(4, weight = 1)

    def destroy(self):
        """End the `tkinter` graphical interface."""
        self.root.destroy()


# End
