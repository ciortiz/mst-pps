"""
Controller for the waveforms-plot interface.
"""

from shared.dialogs import ZoomDialog


class PlotController:
    """Controller for the plot of waveforms."""
    def __init__(self, view_plot, model_plot):
        """
        Args
        ----
        view_plot (receiver.view.plot.PlotView):
            View responsible for creating the plot interface.
        model_plot (receiver.model.plot.PlotModel):
            Model responsible for processing data and logic involved with
            the plot interface.
        """
        self.view_plot = view_plot
        self.model_plot = model_plot

    def zoom(self):
        """Open the time-window controls for both axes."""
        return ZoomDialog(self.view_plot.winfo_toplevel(), self.set_window)

    def set_window(self, limits):
        """Change only the shared time axis, preserving both current scales."""
        self.view_plot.axes.set_xlim(*limits)
        self.view_plot.mpl_canvas.draw_idle()

    def update_plot(self, committed_state, candidate_state):
        """
        Populate the plot canvas with new waveforms.

        Args
        ----
        committed_state, candidate_state (shared.utils.StateVariables):
            Classes containing committed and candidate waveforms,
            respectively.
        """
        axes_pair = (self.view_plot.axes, self.view_plot.twin_axes)
        for axes in axes_pair:
            for line in list(axes.lines):
                if line is not self.view_plot.reference:
                    line.remove()

        self.model_plot.plot_waveforms(
                axes_bt = self.view_plot.axes,
                axes_bp = self.view_plot.twin_axes,
                committed_state=committed_state,
                candidate_state=candidate_state
        )

        # Removing a line leaves its old extrema in the axes' data limits.
        for axes in axes_pair:
            axes.relim()
            axes.set_autoscaley_on(True)
            axes.autoscale_view(scalex = False)

        self.view_plot.mpl_canvas.draw()  # update the canvas


# End
