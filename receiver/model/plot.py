"""
Model for the waveforms-plot interface.
"""

import numpy as np

from constants import ConstantsShared


class PlotModel:
    """Model for the plot of waveforms."""
    def _plot_data(self, axes, data_1, data_2, color):
        """
        Plot up to two datasets on a single axes object.

        Args
        ----
        axes (matplotlib.axes.Axes):
            Axes object being populated.
        data_1, data_2 (numpy.ndarray):
            Plotted and conditionally plotted, respectively, 2-D data.
        color (str):
            Hexadecimal code for the color associated with both datasets.
        """
        axes.plot(
                data_1[:, 0],
                data_1[:, 1],
                color=color,
                linestyle = 'solid'
        )
        if not np.array_equal(data_1, data_2):
            axes.plot(  # overlay `data_2` with `data_1` iff different
                    data_2[:, 0],
                    data_2[:, 1],
                    color=color,
                    linestyle = 'dashed'
            )

    def plot_waveforms(
            self,
            axes_bt,
            axes_bp,
            committed_state,
            candidate_state,
            color_bt=ConstantsShared.BT_PLOT_COLOR,
            color_bp=ConstantsShared.BP_PLOT_COLOR
    ):
        """
        Plot the candidate (if any exist) and committed waveforms.

        Args
        ----
        axes_bt, axes_bp (matplotlib.axes.Axes):
            Axes objects for the BT and BP waveforms, respectively.
        committed_state, candidate_state (shared.utils.StateVariables):
            Classes containing committed and candidate waveforms,
            respectively.
        color_bt, color_bp (str):
            Hexadecimal codes for the colors associated with BT and BP
            datasets, respectively.
        """
        self._plot_data(
                axes = axes_bt,
                data_1 = committed_state.bt_wave,
                data_2 = candidate_state.bt_wave,
                color = color_bt
        )
        self._plot_data(
                axes = axes_bp,
                data_1 = committed_state.bp_wave,
                data_2 = candidate_state.bp_wave,
                color = color_bp
        )


# End
