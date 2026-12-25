"""
Main view -- initialises the full receiver UI.
"""

from receiver.view.commit import CommitView
from receiver.view.plot import PlotView
from receiver.view.root import RootView
from receiver.view.status import StatusView


class View:
    """Canonical view for the receiver application."""
    def __init__(self):
        """Initialise the receiver UI."""
        self.view_root = RootView()

        self.view_status = StatusView(
                master = self.view_root, style = 'Secondary.TLabelframe',
                text = 'MST Status', labelanchor = 'nw',
                row = 0, column = 0, padx = 10, pady = (10, 5),
                sticky = 'we'
        )
        self.view_plot = PlotView(
                master = self.view_root, style = 'Primary.TFrame',
                row = 1, column = 0, padx = 10, pady = 5, sticky = 'nswe'
        )
        self.view_commit = CommitView(
                master = self.view_root, style = 'Primary.TFrame',
                row = 2, column = 0, padx = 10, pady = (5, 10),
                sticky = 'we'
        )

        self._configure_grid_resizing()

    def _configure_grid_resizing(self):
        """Define how the receiver's widgets resize using `grid`."""
        column_resize = [  # only horizontally resizable
                self.view_root,
                self.view_status,
                self.view_plot,
                self.view_plot.frame_canvas,
                self.view_commit
        ]
        for widget in column_resize:
            for column in range(widget.grid_size()[0]):
                widget.grid_columnconfigure(column, weight = 3)

        # Only the plot canvas should also resize vertically
        self.view_root.grid_rowconfigure(1, weight = 3)
        self.view_plot.grid_rowconfigure(0, weight = 3)
        self.view_plot.frame_canvas.grid_rowconfigure(0, weight = 3)

    def mainloop(self):
        """Commence the `tkinter` main thread."""
        self.view_root.mainloop()


# End
