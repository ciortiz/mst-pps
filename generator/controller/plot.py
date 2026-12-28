"""Controller for the waveforms-plot interface."""

from generator.view.plot import PlotType
from shared.dialogs import ZoomDialog


class PlotController:
    """Controller for the plot of waveforms."""
    def __init__(self, view_plot):
        self.view_plot = view_plot

    def zoom(self):
        """Open the time-window controls for both axes."""
        return ZoomDialog(self.view_plot.root, self.set_window)

    def set_window(self, limits):
        """Redraw the selected fields over the specified interval in ms."""
        self.view_plot.x_limit = limits
        self.view_plot.update_plot()

    def show_fields(self, bt, bp):
        """Redraw the selected channels."""
        self.view_plot.show_plot[PlotType.bt_wave] = bt
        self.view_plot.show_plot[PlotType.bp_wave] = bp
        self.view_plot.update_plot()


# End
