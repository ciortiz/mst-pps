"""Views for committing and editing candidate waveforms."""

from generator.view import widgets
from shared import cosmetics


class MagnetisingView:
    """Optional BP compensation controls above the manual editor."""
    def __init__(self, master, styler):
        panel = cosmetics.Frame(
                master, style = 'Primary.TFrame',
                row = 0, column = 0, sticky = 'e'
        )
        self.toggle = cosmetics.Togglebutton(
                panel, styler, text = 'Adjust for magnetising current',
                frame_color = styler.colors['primary bg'],
                row = 0, column = 0, sticky = 'e'
        )
        self.interval = cosmetics.Frame(
                panel, style = 'Primary.TFrame',
                row = 1, column = 0, sticky = 'e'
        )
        self.entries = []
        for column, text in ((0, 'Plasma flat-top (ms):'), (2, 'to')):
            cosmetics.Label(
                    self.interval, text = text, style = 'Primary.TLabel',
                    row = 0, column = column, padx = 4
            )
            self.entries.append(cosmetics.FloatValidatedEntry(
                    self.interval, width = 5, row = 0, column = column + 1
            ))
        self.interval.grid_remove()
        self.notice = cosmetics.Notice(
                panel, text = '', style = 'Primary.TLabel', font = 'small',
                row = 2, column = 0, sticky = 'e', wraplength = 340
        )
        self.valid = True


class FactsSheet:
    """Static display providing useful machine-hardware information."""
    def __init__(self, constants, master):
        """
        Initialise the interface for the static hardware facts-sheet.

        Args
        ----
        constants (constants.ConstantsGenerator):
            Instance of the application's global-constants class.
        master (tkinter.Widget):
            Parent widget.
        """

        # Transformers
        self.label_BT_transformer = cosmetics.Label(
                master,
                text = 'BT',
                style = 'Secondary.TLabel',
                row = 0, column = 1, padx = 30, pady = (5, 1)
        )
        self.label_BP_transformer = cosmetics.Label(
                master,
                text = 'BP',
                style = 'Secondary.TLabel',
                row = 0, column = 2, padx = (30, 5), pady = (5, 1)
        )

        # Windings
        self.label_windings = cosmetics.Label(
                master,
                text = 'Turns ratios:',
                style = 'Secondary.TLabel',
                row = 1, column = 0, padx = 10, pady = 1
        )
        self.label_BT_windings = cosmetics.Label(
                master,
                text = f'{constants.BT_TURNS_RATIO}:1',
                style = 'Secondary.Static.TLabel',
                row = 1, column = 1, padx = 30, pady = 1
        )
        self.label_BP_windings = cosmetics.Label(
                master,
                text = f'{constants.BP_TURNS_RATIO}:1',
                style = 'Secondary.Static.TLabel',
                row = 1, column = 2, padx = (30, 5), pady = 1
        )

        # Triplets
        self.label_triplets = cosmetics.Label(
                master,
                text = 'No. of triplets:',
                style = 'Secondary.TLabel',
                row = 2, column = 0, padx = 10, pady = 1
        )
        self.label_BT_triplets = cosmetics.Label(
                master,
                text = f'{constants.BT_TRIPLETS}',
                style = 'Secondary.Static.TLabel',
                row = 2, column = 1, padx = 30, pady = 1
        )
        self.label_BP_triplets = cosmetics.Label(
                master,
                text = f'{constants.BP_TRIPLETS}',
                style = 'Secondary.Static.TLabel',
                row = 2, column = 2, padx = (30, 5), pady = 1
        )

        # Limits
        self.label_limits = cosmetics.Label(
                master,
                text = 'Max. primary:',
                style = 'Secondary.TLabel',
                row = 3, column = 0, padx = 10, pady = (1, 5)
        )
        self.label_BT_limits = cosmetics.Label(
                master,
                text = f'{constants.BT_LIMITS[1]} kA',
                style = 'Secondary.Static.TLabel',
                row = 3, column = 1, padx = 30, pady = (1, 5)
        )
        self.label_BP_limits = cosmetics.Label(
                master,
                text = f'{constants.BP_LIMITS[1]} kA',
                style = 'Secondary.Static.TLabel',
                row = 3, column = 2, padx = (30, 5), pady = (1, 5)
        )


class CommitView:
    """Interface for committing waveforms to the common file."""
    def __init__(self, view, master):
        """
        Initialise the waveform-committing interface.

        Args
        ----
        view (generator.view.main.View):
            Instance of the signal generator interface.
        master (tkinter.Widget):
            Parent widget.
        """
        self.view = view

        # Buttons
        self.busy = False
        self.button_commit = cosmetics.Button(
                master,
                text = 'Commit',
                style = 'Success.TButton',
                state = 'disabled',
                row = 0, column = 0, padx = 7
        )

    def sync_commit_state(self):
        """Only enable publication of validated, displayed candidates."""
        model = self.view.model
        enabled = (
                not self.busy and model.commit_is_needed
                and self.view.magnetising.valid
                and model.subscriber.is_alive
                and model.subscriber.message_received
                and all(t.is_updated for t in self.view.field_entries.text_list)
        )
        if self.button_commit.instate(['disabled']) == enabled:
            state = 'normal' if enabled else 'disabled'
            self.button_commit.configure(state = state)


class ButtonPanel:
    """Interface for controls associated with candidate waveforms."""
    def __init__(self, view, master):
        """
        Initialise the interface for controlling candidates.

        Args
        ----
        view (generator.view.main.View):
            Instance of the signal generator interface.
        master (tkinter.Widget):
            Parent widget.
        """
        self.view = view

        # Buttons
        self.button_clear = cosmetics.Button(
                master,
                text = 'Clear changes',
                style = 'Small.Solid.Secondary.TButton',
                row = 0, column = 0, padx = 24
        )
        self.button_revert = cosmetics.Button(
                master,
                text = 'Previous',
                style = 'Small.Solid.Secondary.TButton',
                row = 0, column = 1, padx = 24
        )


class FieldEntries:
    """Interface for manually editing candidate waveforms."""
    def __init__(self, view, master):
        """
        Initialise the manual-waveform-editing interface.

        Args
        ----
        view (generator.view.main.View):
            Instance of the signal generator interface.
        master (tkinter.Widget):
            Parent widget.
        """
        self.view = view
        self.text_list = []

        # Frames
        master.grid_columnconfigure((0, 1), weight = 1, uniform = 'field')
        self.frame_BT_primary = cosmetics.Frame(
                master, style = 'Primary.TFrame',
                row = 0, column = 0, padx = (0, 24), sticky = 'ew'
        )
        self.frame_BP_primary = cosmetics.Frame(
                master, style = 'Primary.TFrame',
                row = 0, column = 1, padx = (24, 0), sticky = 'ew'
        )
        for frame in (self.frame_BT_primary, self.frame_BP_primary):
            frame.grid_columnconfigure(0, weight = 1)

        # Labels
        self.label_BT_primary = cosmetics.Label(
                self.frame_BT_primary, text = 'BT Pri. (ms, kA)',
                style = 'Primary.Important.TLabel',
                row = 0, column = 0, pady = 3
        )
        self.label_BP_primary = cosmetics.Label(
                self.frame_BP_primary, text = 'BP Pri. (ms, kA)',
                style = 'Primary.Important.TLabel',
                row = 0, column = 0, pady = 3
        )

        # Texts
        self.text_BT_primary = widgets.ValidatedBTText(
                self.frame_BT_primary,
                styler = view.cosmetics,
                view=view,
                row = 1, column = 0, pady = 3, sticky = 'ew'
        )
        self.text_list.append(self.text_BT_primary)
        self.text_BP_primary = widgets.ValidatedBPText(
                self.frame_BP_primary,
                styler = view.cosmetics,
                view=view,
                row = 1, column = 0, pady = 3, sticky = 'ew'
        )
        self.text_list.append(self.text_BP_primary)

        # Scrollbars
        BT_scrollbar = cosmetics.Scrollbar(
                self.frame_BT_primary, orient = 'vertical',
                command = self.text_BT_primary.yview,
                row = 1, column = 1, pady = 3, sticky = 'ns'
        )
        self.text_BT_primary.configure(
                yscrollcommand = BT_scrollbar.set
        )
        BP_scrollbar = cosmetics.Scrollbar(
                self.frame_BP_primary, orient = 'vertical',
                command = self.text_BP_primary.yview,
                row = 1, column = 1, pady = 3, sticky = 'ns'
        )
        self.text_BP_primary.configure(
                yscrollcommand = BP_scrollbar.set
        )

        # Populate the text widgets on instantiation
        self.reload_field_entries()

    def reload_field_entries(self):
        """Populate field entries with temporary-state arrays."""
        state = self.view.model.temp_state
        self.text_BT_primary.display(state.bt_wave)
        self.text_BP_primary.display(state.bp_wave)
        self.view.label_notice.configure(text = '')


# End
