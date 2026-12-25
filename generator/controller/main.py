"""Define the user's interactions with the generator interface."""

from tkinter import messagebox

from generator.controller.commit import CommitController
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
        view.root.protocol('WM_DELETE_WINDOW', self.on_closing)
        self.controller_commit = CommitController(view, model)
        accept = self.controller_commit.legitimise_candidates
        self.controller_RFP = TemplateController(
                view.RFP_page, TemplateModel.RFP_arrays, accept
        )
        self.controller_tokamak = TemplateController(
                view.tokamak_page, TemplateModel.tokamak_arrays, accept
        )
        self.controller_status = StatusController(view, model.subscriber)
        self.view.mainloop()

    def on_closing(self):
        """Terminate the `tkinter` application via the X button."""
        if messagebox.askokcancel(
                'Quit',
                'Close the application?'
        ):
            self.view.destroy()


# End
