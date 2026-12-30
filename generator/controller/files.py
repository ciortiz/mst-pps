"""Controller for local waveform files and archived MST demands."""

from concurrent.futures import Future
import os
from threading import Thread
from tkinter import filedialog, messagebox

from ..model import validators
from ..model.archive import load_shot
from ..model.files import load_waveforms, save_waveforms
from ..view.operations import ShotDialog


def load_archive(view, accept):
    """Read only the selected nodes and retain other plotted demand."""
    def read(number, channel, future):
        try:
            future.set_result(load_shot(number, channel))
        except Exception as error:
            future.set_exception(error)

    def start(number, channel):
        future = Future()
        Thread(
                target = read, args = (number, channel, future), daemon = True
        ).start()

        def monitor():
            if not future.done():
                dialog.after(100, monitor)
                return
            if future.exception():
                dialog.failed(future.exception())
                return
            waves = future.result()
            state = view.model.temp_state
            if channel == 'BT':
                accept(waves[0], state.bp_wave)
            elif channel == 'BP':
                accept(state.bt_wave, waves[0])
            else:
                accept(*waves)
            dialog.destroy()

        dialog.after(100, monitor)

    dialog = ShotDialog(view.view_root, start)


def load_local(view, accept):
    """
    Load waveform data from a local file into the temporary-state arrays.

    Args
    ----
    view (generator.view.main.View):
        Instance of the signal generator interface.
    accept (callable):
        Callback that installs the validated candidate waveforms.
    """
    file_path = filedialog.askopenfilename(
            initialdir = view.constants.SAVE_DIR,
            title = 'Load Waveforms',
            filetypes = [('CSV Files', '*.csv')],
            parent = view.view_root
    )

    if not file_path:
        return

    try:
        BT_arr, BP_arr = load_waveforms(file_path)
        if not validators.full_order_validator(BT_arr, BP_arr):
            messagebox.showerror(
                    'Error -- Disordered Waveforms',
                    f'File:\n\n{file_path}\n\ncannot be loaded. The data'
                    ' must be in chronological order.'
            )
            return

        if not validators.full_limits_validator(BT_arr, BP_arr, view.constants):
            messagebox.showerror(
                    'Error -- Limits Exceeded',
                    f'File:\n\n{file_path}\n\ncannot be loaded. Data'
                    ' elements exceed numerical limits.'
            )
            return

        accept(BT_arr, BP_arr)
        messagebox.showinfo(
                'Success',
                'Waveforms loaded successfully!'
        )
    except ValueError:
        messagebox.showerror(
                'Error -- Invalid Format',
                f'File:\n\n{file_path}\n\nis incorrectly formatted and'
                ' thus cannot be loaded.'
        )
    except Exception as e:
        messagebox.showerror(
                'Error -- Load Failed',
                f'An unexpected error occurred:\n\n{e}'
        )


def save_local(view):
    """
    Save temporary-state waveforms locally.

    Args
    ----
    view (generator.view.main.View):
        Instance of the signal generator interface.

    """
    if not all(txt.is_updated for txt in view.field_entries.text_list):
        return

    base_dir = view.constants.SAVE_DIR
    abs_base_dir = os.path.abspath(base_dir)

    file_path = filedialog.asksaveasfilename(
            initialdir = base_dir,
            title = 'Save Candidate Waveforms',
            defaultextension = '.csv',
            filetypes = [('CSV Files', '*.csv')],
            parent = view.view_root
    )

    if not file_path:
        return

    if os.path.commonpath([abs_base_dir, file_path]) == abs_base_dir:
        try:
            save_waveforms(file_path, view.model.temp_state)

            messagebox.showinfo(
                    'Success',
                    'Waveforms saved successfully!'
            )
        except PermissionError:
            messagebox.showerror(
                    'Error -- Permission Denied',
                    'You do not have permission to save to:\n\n'
                    f'{file_path}.\n\nPlease choose a different directory.'
            )
        except OSError as e:
            messagebox.showerror(
                    'File System Error',
                    'Failed to save waveforms due to a file system'
                    f' error:\n\n{e}'
            )
        except Exception as e:
            messagebox.showerror(
                    'Error -- Unable to Save',
                    f'An unexpected error occurred:\n\n{e}'
            )
    else:
        messagebox.showerror(
                'Error -- Save Restriction',
                f'Files can only be saved within:\n\n{abs_base_dir}.'
        )


# End
