"""
View for the waveforms-plot interface.
"""

import matplotlib as mpl
mpl.use('TkAgg')
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from constants import ConstantsShared
from shared.cosmetics import Frame


class PlotView(Frame):
    """Interface for the plot of waveforms."""
    def __init__(self, master, **kwargs):
        """
        Create the plot interface and permanent plot elements.

        Args
        ----
        master (tkinter.Widget):
            Parent widget shared among the status, plot and commit
            interfaces.
        **kwargs:
            Additional keyword arguments inherited from the superclass
            `shared.cosmetics.Frame`.
        """
        super().__init__(master=master, **kwargs)

        self._init_matplotlib_elements()
        self._init_widgets()

    def _init_matplotlib_elements(
            self,
            mpl_params=ConstantsShared.MPL_PARAMS,
            figure_size=ConstantsShared.FIGURE_SIZE,
            time_interval=ConstantsShared.TIME_INTERVAL,
            label_bt=ConstantsShared.BT_PLOT_LABEL,
            label_bp=ConstantsShared.BP_PLOT_LABEL,
            color_bt=ConstantsShared.BT_PLOT_COLOR,
            color_bp=ConstantsShared.BP_PLOT_COLOR
    ):
        """
        Instantiate fixed `matplotlib` plot elements.

        Args
        ----
        mpl_params (dict):
            Mapper of global `matplotlib` styling parameters to custom
            values.
        figure_size (tuple):
            Width and height, respectively, of the figure object.
        time_interval (list):
            Time interval, in ms, over which the PPS operate.
        label_bt, label_bp (str):
            y-axis labels for the BT and BP datasets, respectively.
        color_bt, color_bp (str):
            Hexadecimal codes for the colors associated with BT and BP
            datasets, respectively.
        """
        mpl.rcParams.update(mpl_params)

        self.figure = Figure(figure_size, layout = 'constrained')

        self.axes = self.figure.add_subplot()
        self.twin_axes = self.axes.twinx()
        self.axes.set_xlabel('Time (ms)')
        self.axes.set_xlim(*time_interval)
        self.reference = self.axes.axvline(  # time=0 reference line
                0,
                color = 'black',
                linestyle = 'solid',
                linewidth = 1,
                alpha = 0.3
        )

        self.axes.set_ylabel(label_bt, color = color_bt)
        self.axes.tick_params(
                axis = 'y',
                color = color_bt,
                labelcolor = color_bt
        )
        self.twin_axes.set_ylabel(label_bp, color = color_bp)
        self.twin_axes.tick_params(
                axis = 'y',
                color = color_bp,
                labelcolor = color_bp
        )

    def _init_widgets(self):
        """Initialise the plot canvas."""
        self.frame_canvas = Frame(
                master = self, style = 'Border.Secondary.TFrame',
                row = 0, column = 0, sticky = 'nswe'
        )
        self.mpl_canvas = FigureCanvasTkAgg(
                self.figure,
                master = self.frame_canvas
        )
        self.mpl_canvas.get_tk_widget().grid(
                row = 0, column = 0,
                padx = 0.5, pady = 0.5,  # leave room to show frame borders
                sticky = 'nswe'
        )


# End
