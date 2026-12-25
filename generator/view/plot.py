"""
This script defines objects associated with the front-panel figure display
of the PPS signal generator.
"""

from enum import Enum

import matplotlib
matplotlib.use('TkAgg')
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np

from shared.dialogs import ZoomDialog


class PlotType(Enum):
    """
    Enumeration denoting plot types.

    Notes
    -----
    Attribute names follow the names of the field attributes inside of the
        `shared.utils.StateVariables` object.
    """
    bt_wave = r'$B_{t,pri}$ (kA)'
    bp_wave = r'$B_{p,pri}$ (kA)'


class PlotView:
    """Front-panel figure plot of the signal generator."""
    def __init__(self, view, master):
        """
        Initialise the figure interface.

        Args
        ----
        view (generator.view.main.View):
            Instance of the signal generator interface.
        master (tkinter.Widget):
            Parent widget.
        """
        self.view = view
        self.colors = view.cosmetics.colors
        self.constants = view.constants
        self.show_plot = {PlotType.bt_wave: True, PlotType.bp_wave: True}
        self.x_limit = self.constants.TIME_INTERVAL

        self.init_figure_and_canvas(master)

    def init_figure_and_canvas(self, master):
        """
        Embed a `Figure` object inside of a `matplotlib` canvas.

        Args
        ----
        master (tkinter.Widget):
            Parent widget.
        """
        self.figure = Figure(
                figsize = self.constants.FIGURE_SIZE, layout = 'constrained'
        )
        self.mpl_canvas = FigureCanvasTkAgg(self.figure, master)

        # Access `tkinter` component of canvas to configure cosmetics
        tk_canvas = self.mpl_canvas.get_tk_widget()
        tk_canvas.configure(bg = self.colors['secondary bg'])
        tk_canvas.grid(row = 0, column = 0, sticky = 'nswe')

    def populate_axes(
            self,
            axes,
            y_label,
            color,
            commit_data,
            temp_data
    ):
        """
        Populate and customise an `Axes` object.

        Args
        ----
        axes (matplotlib.axes.Axes):
            `Axes` object being populated.
        y_label (str):
            y-axis label.
        color (str):
            Curve color.
        commit_data (array-like):
            Data of the committed state.
        temp_data (array-like):
            Data of the temporary state.
        """
        axes.set_ylabel(y_label)
        axes.set_xlabel('Time (ms)')
        axes.axhline(
                0,
                color = self.colors['primary fg'],
                linestyle = 'solid',
                linewidth = 1,
                alpha = 1
        )
        axes.axvline(
                0,
                color = self.colors['primary fg'],
                linestyle = 'solid',
                linewidth = 1,
                alpha = 0.3
        )
        axes.plot(
                commit_data[:, 0], commit_data[:, 1],
                color=color, linestyle = 'solid'
        )
        if not np.array_equal(temp_data, commit_data):
            axes.plot(  # overlay candidate data with committed
                    temp_data[:, 0], temp_data[:, 1],
                    color=color, linestyle = 'dashed'
            )
        axes.set_xlim(*self.x_limit)

        # Add twin axes to present y-scalings in MST-friendly units
        min_y, max_y = axes.get_ylim()
        twin_axes = axes.twinx()
        if y_label == PlotType.bt_wave.value:
            twin_axes.set_ylim(
                    min_y * self.constants.ITPRI_TO_BTW,
                    max_y * self.constants.ITPRI_TO_BTW
            )
            twin_axes.set_ylabel(r'$B_t(a)$ (G)')
        elif y_label == PlotType.bp_wave.value:
            twin_axes.set_ylim(
                    min_y * self.constants.IPPRI_TO_IP,
                    max_y * self.constants.IPPRI_TO_IP
            )
            twin_axes.set_ylabel(r'$I_p$ (kA)')

    def generate_axes(self, active_plots):
        """
        Generate an `Axes` object for each active plot.

        Args
        ----
        active_plots (list):
            List of plots toggled active.
        """
        commit_var = self.view.model.commit_state
        temp_var = self.view.model.temp_state

        number_of_plots = len(active_plots)
        axes_list = []
        for i, plot_type in enumerate(active_plots):
            if number_of_plots != 1:
                # Generalise the structure for multiple plots
                axes_list.append(self.figure.add_subplot(
                        number_of_plots, 1, i + 1
                ))
            else:
                axes_list.append(self.figure.add_subplot(111))

            self.populate_axes(
                    axes = axes_list[i],
                    y_label = plot_type.value,
                    color = self._get_curve_color(plot_type),
                    commit_data = self._get_array(commit_var, plot_type),
                    temp_data = self._get_array(temp_var, plot_type)
            )

    def _get_array(self, state_variable, plot_type):
        """
        Helper method to set the data array based on the plot type.

        Args
        ----
        state_variable (shared.utils.StateVariables):
            State variable whose data array is being retrieved.
        plot_type (PlotType):
            Type of plot for which the array is being set.

        Returns
        -------
        numpy.ndarray:
            Data array associated with the plot type.
        """
        return getattr(state_variable, plot_type.name)

    def _get_curve_color(self, plot_type):
        """
        Helper method to set the curve color based on the plot type.

        Args
        ----
        plot_type (PlotType):
            Type of plot for which the color is being set.

        Returns
        -------
        str:
            Hexadecimal or string code for the curve color.
        """
        if plot_type == PlotType.bt_wave:
            return self.constants.BT_PLOT_COLOR
        elif plot_type == PlotType.bp_wave:
            return self.constants.BP_PLOT_COLOR

    def update_plot(self):
        """Populate the `matplotlib` canvas with new plots."""
        self.figure.clf()
        active_plots = [
                plot_type for plot_type in PlotType if
                self.show_plot[plot_type]
        ]
        self.generate_axes(active_plots)
        self.mpl_canvas.draw()


class ZoomControls(ZoomDialog):
    """Time-window controls for the signal generator plots."""
    def __init__(self, view, magnetics_plot):
        """
        Args
        ----
        view (generator.view.main.View):
            Generator interface containing the parent window.
        magnetics_plot (PlotView):
            Plot to redraw when the time window changes.
        """
        self.magnetics_plot = magnetics_plot
        super().__init__(view.root, self.set_window)

    def cancel(self):
        """Leave the displayed time window unchanged."""
        self.popup.destroy()

    def set_window(self, limits):
        """Redraw the selected fields over the specified interval in ms."""
        self.magnetics_plot.x_limit = limits
        self.magnetics_plot.update_plot()


# End
