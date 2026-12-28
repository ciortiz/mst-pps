"""Define the user's interactions with the generator interface."""

from generator.controller.commit import CommitController
from generator.controller.plot import PlotController
from generator.controller.root import RootController
from generator.controller.status import StatusController
from generator.controller.templates import TemplateController
from generator.model.templates import TemplateModel


class Controller:
    """Canonical controller for the generator application."""
    def __init__(self, view, model):
        """
        Initialise the controllers and execute asynchronous routines.

        Args
        ----
        view (generator.view.main.View):
            Canonical view that generates the generator interface.
        model (generator.model.main.Model):
            Canonical model that instantiates all models for the generator.
        """
        self.view = view
        self.model = model
        view.populate(model)
        self.controller_plot = PlotController(view.view_plot)
        self.controller_root = RootController(
                view.view_root, view.notebook_waveforms, self.controller_plot
        )
        self.controller_commit = CommitController(view, model)
        accept = self.controller_commit.legitimise_candidates
        self.controller_RFP = TemplateController(
                view.RFP_page, TemplateModel.RFP_arrays, accept
        )
        self.controller_tokamak = TemplateController(
                view.tokamak_page, TemplateModel.tokamak_arrays, accept
        )
        self.controller_status = StatusController(
                view, model.subscriber, self.controller_commit.magnetising.poll
        )
        self.view.mainloop()


# End
