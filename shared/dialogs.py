"""Help, progress and plot dialogs common to both applications."""

import tkinter as tk
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText

from constants import ConstantsShared
from shared import cosmetics
from shared.validation import Validation, watch


def show_help(root, guide):
    """
    Open the local operator guide in a scrollable window.

    Args
    ----
    root (tkinter.Tk):
        Parent application window.
    guide (pathlib.Path):
        Application README containing headings and plain-text paragraphs.
    """
    if 'help' in root.children:
        popup = root.children['help']
        popup.deiconify()
        popup.lift()
        return popup

    try:
        contents = guide.read_text(encoding = 'utf-8')
    except OSError as error:
        messagebox.showerror('Help unavailable', str(error), parent = root)
        return

    popup = tk.Toplevel(root, name = 'help')
    popup.title(f'{root.title()} - Help')
    popup.transient(root)
    popup.bind('<Escape>', lambda event: popup.destroy())
    body = ScrolledText(
            popup, wrap = 'word', width = 76, height = 29,
            padx = 20, pady = 12, borderwidth = 0,
            font = 'custom default', spacing2 = 2
    )
    body.pack(fill = 'both', expand = True)
    body.tag_configure('title', font = 'big button', spacing3 = 8)
    body.tag_configure(
            'question', font = 'important', spacing1 = 10, spacing3 = 4,
            foreground = ConstantsShared.COLORS['primary shadow']
    )
    for paragraph in contents.strip().split('\n\n'):
        if paragraph.startswith('# '):
            body.insert('end', paragraph[2:] + '\n', 'title')
        elif paragraph.startswith('## '):
            body.insert('end', paragraph[3:] + '\n', 'question')
        else:
            body.insert('end', paragraph.replace('\n', ' ') + '\n\n')
    body.configure(state = 'disabled')
    body.focus_set()
    return popup


class ZoomDialog:
    """Select a time interval for the waveform display."""
    def __init__(self, root, apply_window):
        """
        Args
        ----
        root (tkinter.Tk):
            Parent application window.
        apply_window (callable):
            Apply the ordered pair of limits in ms to the plot.
        """
        self.apply_window = apply_window
        self.popup = tk.Toplevel(root)
        self.popup.title('Zoom Controls')
        self.popup.transient(root)
        self.popup.resizable(False, False)
        panel = cosmetics.Frame(
                self.popup, style = 'Secondary.TFrame',
                row = 0, column = 0, padx = 10, pady = 10
        )
        fields = cosmetics.Frame(
                panel, style = 'Secondary.TFrame',
                row = 0, column = 0, padx = 5, pady = (10, 2)
        )
        self.var_min_time = tk.StringVar(self.popup)
        self.var_max_time = tk.StringVar(self.popup)
        self.entries = []
        for column, label, variable in (
                (0, 'Time window (ms):', self.var_min_time),
                (2, 'to', self.var_max_time)
        ):
            cosmetics.Label(
                    fields, text = label, style = 'Secondary.TLabel',
                    row = 0, column = column, padx = 5
            )
            entry = cosmetics.FloatValidatedEntry(
                    fields, textvariable = variable, width = 5,
                    row = 0, column = column + 1, padx = 5, pady = 5
            )
            self.entries.append(entry)
            watch(entry, self.validate_fields)
        self.notice = cosmetics.Notice(
                panel, text = '', style = 'Secondary.Danger.TLabel',
                row = 1, column = 0, pady = 2
        )
        buttons = cosmetics.Frame(
                panel, style = 'Secondary.TFrame', row = 2, column = 0
        )
        actions = (
                ('Reset', self.reset, 'Solid.Secondary.TButton'),
                ('Cancel', self.cancel, 'Outlined.Danger.TButton'),
                ('Done', self.done, 'Solid.Primary.TButton')
        )
        for column, (label, command, style) in enumerate(actions):
            button = cosmetics.Button(
                    buttons, text = label, command = command, style = style,
                    row = 0, column = column, padx = 10, pady = 5
            )
            if label == 'Done':
                self.button_done = button
        self.popup.bind('<Return>', lambda event: self.done())
        self.popup.bind('<Escape>', lambda event: self.cancel())
        self.reset()

    def reset(self):
        """Restore the limits of the PPS operating window."""
        start, stop = ConstantsShared.TIME_INTERVAL
        self.var_min_time.set(start)
        self.var_max_time.set(stop)
        self.validate_fields()

    def cancel(self):
        """Close without changing the plot."""
        self.popup.destroy()

    def validate_fields(self, event = None, editing = False):
        """Round and check both times without changing the plot."""
        check = Validation(event, editing)
        start, stop = [check.time(entry) for entry in self.entries]
        if start is not None and start == stop:
            check.reject('Choose two distinct times.', *self.entries)
        if check.show(self.notice, self.button_done):
            return tuple(sorted((start, stop)))

    def done(self):
        """Redraw only after both times have been validated."""
        limits = self.validate_fields()
        if limits is not None:
            self.apply_window(limits)
            self.popup.destroy()


def grab_when_visible(dialog):
    """Take the local grab once Tk has mapped the dialog and its parent."""
    def on_map(event):
        if event.widget is dialog and dialog.winfo_viewable():
            dialog.unbind('<Map>', binding)
            dialog.grab_set()
            dialog.focus_set()

    binding = dialog.bind('<Map>', on_map, add = '+')


class ProgressDialog(tk.Toplevel):
    """Brief, self-closing feedback for an operation."""
    def __init__(self, root, title, text):
        super().__init__(root)
        self.withdraw()
        self.transient(root)
        self.title(title)
        self.resizable(False, False)
        self.protocol('WM_DELETE_WINDOW', lambda: None)
        frame = cosmetics.Frame(
                self, style = 'Primary.TFrame', row = 0, column = 0
        )
        self.label = cosmetics.Label(
                frame, text = text,
                style = 'Primary.Important.TLabel', anchor = 'center',
                row = 0, column = 0, padx = 20, pady = (16, 6)
        )
        self.bar = cosmetics.Progressbar(
                frame, mode = 'indeterminate', length = 240,
                style = 'Success.TProgressbar',
                row = 1, column = 0, padx = 20, pady = (0, 18)
        )
        self.update_idletasks()
        x = root.winfo_rootx() + (
                root.winfo_width() - self.winfo_reqwidth()
        ) // 2
        y = root.winfo_rooty() + (
                root.winfo_height() - self.winfo_reqheight()
        ) // 2
        self.geometry(f'+{max(0, x)}+{max(0, y)}')
        grab_when_visible(self)
        self.deiconify()
        self.bar.start(10)

    def complete(self, text):
        """Show successful completion briefly without requiring dismissal."""
        self.bar.stop()
        self.bar.configure(mode = 'determinate', value = 100)
        self.label.configure(text = text)
        self.timer = self.after(650, self.destroy)

    def destroy(self):
        """Cancel pending dismissal if the application closes first."""
        if getattr(self, 'timer', None):
            self.after_cancel(self.timer)
            self.timer = None
        super().destroy()


# End
