"""Validation notices and coordination of bound widgets."""

from constants import ConstantsGenerator as PPS


SYNTAX_ERROR_LABEL = 'Fill all entries with numerical values only.'
LIMITS_ERROR_LABEL = (
        f'Keep times within {PPS.TIME_INTERVAL} ms, '
        f'BT within +/-{PPS.BT_MAX_PRIMARY} kA and '
        f'BP within +/-{PPS.BP_MAX_PRIMARY} kA.'
)
ORDER_ERROR_LABEL = 'Ensure that events are in chronological order.'
UPDATE_WARNING_LABEL = 'Leave the text box to validate changes.'


def clear_feedback(page):
    """Remove validation notices after restoring known settings."""
    for entry in page.entry_list:
        entry.configure(style = 'Valid.TEntry')
    page.label_notice.configure(text = '')
    page.button_preview.configure(state = 'normal')


# End
