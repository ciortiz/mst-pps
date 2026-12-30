"""Display session errors without calling Tk from worker threads."""

import logging
from queue import Empty, SimpleQueue
from tkinter import font

from shared.cosmetics import Frame, Scrollbar, Text


class ErrorHandler(logging.Handler):
    """Collect formatted errors, including those before Tk starts."""
    def __init__(self):
        super().__init__(logging.ERROR)
        self.messages = SimpleQueue()
        self.setFormatter(logging.Formatter(
                '%(asctime)s - %(levelname)s - %(message)s', '%H:%M:%S'
        ))

    def emit(self, record):
        self.messages.put(self.format(record))


class ErrorLog(Frame):
    """Keep the history scrollable and preserve the operator's position."""
    def __init__(self, master, handler, **kwargs):
        super().__init__(master, **kwargs)
        self.handler = handler
        self.grid_columnconfigure(0, weight = 1)
        self.grid_rowconfigure(0, weight = 1)
        bar = Scrollbar(
                self, orient = 'vertical', row = 0, column = 1, sticky = 'ns'
        )
        styler = self.winfo_toplevel().custom_theme
        self.body = font.Font(family = 'helvetica', size = 8)
        self.prefix = self.body.copy()
        self.prefix.configure(weight = 'bold')
        self.text = Text(
                self, styler, state = 'disabled', yscrollcommand = bar.set,
                row = 0, column = 0, sticky = 'nsew'
        )
        # Allow 20% more width than the 16-character waveform editors.
        width = 1.2 * styler.custom_default_font.measure('0' * 16)
        self.text.configure(
                width = round(width / self.body.measure('0')), height = 6,
                wrap = 'word', font = self.body, setgrid = False
        )
        self.text.tag_configure('prefix', font = self.prefix)
        self.empty = True
        self.text.configure(state = 'normal')
        self.text.insert('end', 'No errors this session.')
        self.text.configure(state = 'disabled')
        bar.configure(command = self.text.yview)
        self.bind('<Destroy>', self.close)
        self.timer = self.after(200, self.refresh)

    def refresh(self):
        """Append new errors and follow the tail when already at the end."""
        messages = []
        try:
            while len(messages) < 100:
                messages.append(self.handler.messages.get_nowait())
        except Empty:
            pass
        if messages:
            follow = self.text.yview()[1] >= .999
            self.text.configure(state = 'normal')
            if self.empty:
                self.text.delete('1.0', 'end')
                self.empty = False
            for message in messages:
                parts = message.split(' - ', 2)
                if len(parts) == 3:
                    stamp, level, message = parts
                    prefix = f'{stamp} - {level} -'
                    self.text.insert('end', prefix, 'prefix')
                    message = ' ' + message
                self.text.insert('end', message + '\n', ())
            self.text.configure(state = 'disabled')
            if follow:
                self.text.see('end')
        self.timer = self.after(200, self.refresh)

    def close(self, event):
        self.after_cancel(self.timer)
        logging.getLogger().removeHandler(self.handler)
        self.handler.close()


# End
