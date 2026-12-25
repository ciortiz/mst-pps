"""Validation notices and coordination of bound widgets."""

from tkinter import messagebox


SYNTAX_ERROR_LABEL = 'Fill all entries with numerical values only.'
LIMITS_ERROR_LABEL = 'One or more values exceed the allowed limits.'
ORDER_ERROR_LABEL = 'Ensure that events are in chronological order.'
UPDATE_WARNING_LABEL = 'Leave the text box to validate changes.'


def generic_error_popup():
    """Generate a generic error pop-up."""
    title = 'Error'
    message = 'An error has occurred. Please try again later.'
    messagebox.showerror(title, message)


def validation_error_popup(view, outcome):
    """
    Generate an error pop-up detailing a failed validation.

    Args
    ----
    view (generator.view.main.View):
        Instance of the signal generator interface.
    outcome (str):
        Specifier of the manner of validation failure.
    """
    time_limits = view.constants.TIME_INTERVAL
    BT_limits = view.constants.BT_LIMITS
    BP_limits = view.constants.BP_LIMITS

    error_messages = {
            'syntax failure': (
                    'Input Error',
                    'Ensure that all entries are filled in and contain'
                    ' only numerical values.'
            ),
            'limits failure': (
                    'Error -- Limits Exceeded',
                    f'Ensure time values are within {time_limits} ms,'
                    f' BT currents are within {BT_limits} kA and BP'
                    f' currents are within {BP_limits} kA.'
            ),
            'order failure': (
                    'Error -- Disordered Events',
                    'Ensure that all events are in chronological order.'
            )
    }

    title, message = error_messages.get(outcome, (None, None))
    if title and message:
        messagebox.showerror(title, message)
    else:
        generic_error_popup()


### Action-oriented validation functions ###


def override_entry_validations(entry_list):
    """
    Reset operational and cosmetic properties, of all entries within an
    entry list, to those corresponding to successful validations.

    Args
    ----
    entry_list (list):
        List containing all entries relevant to an interface.
    """
    entries_to_update = [
            entry for entry in entry_list if
            not entry.is_validated or entry.validation != 'success'
    ]
    if not entries_to_update:
        return

    for entry in entries_to_update:
        entry.is_validated = True
        entry.validation = 'success'
        entry.update_entry_style('Valid.TEntry')
    entries_to_update[0].update_bound_widgets('normal', '')


def entry_validator(entry_list):
    """
    Force the execution of validation protocols for all entries in a list
    whose validation protocols have not yet been called.

    Args
    ----
    entry_list (list):
        List containing all entries relevant to an interface.

    Returns
    -------
    outcome (str):
        Specifier of the validation outcome.
    """
    entries_to_validate = [e for e in entry_list if not e.is_validated]
    if not entries_to_validate:
        return 'success'

    for entry in entries_to_validate:
        entry.focus_out_validator()
    outcomes_list = [e.validation for e in entries_to_validate]
    entries_to_validate[0].configure_interface(outcomes_list)

    if all(outcome == 'success' for outcome in outcomes_list):
        return 'success'
    elif 'syntax failure' in outcomes_list:
        return 'syntax failure'
    elif 'limits failure' in outcomes_list:
        return 'limits failure'


# End
