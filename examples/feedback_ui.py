"""Standalone example of the original commit feedback panel."""

import tkinter as tk
from tkinter import ttk

class FeedbackUI(tk.Frame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)

        # Frame for label and progress bar
        feedback_frame = tk.Frame(self)
        feedback_frame.pack(side=tk.LEFT, padx=10, pady=10)

        # Label
        self.label = tk.Label(
                feedback_frame, text='Status', font=('Arial', 12),
                bg='white', width=20, anchor='w'
        )
        self.label.pack(pady=(0, 5))

        # Progress bar
        self.progress = ttk.Progressbar(
                feedback_frame, orient='horizontal',
                mode='determinate', length=200
        )
        self.progress.pack()

        # Commit button
        self.commit_button = tk.Button(
                self, text='Commit', font=('Arial', 12), width=10,
                command=self.on_commit
        )
        self.commit_button.pack(side=tk.RIGHT, padx=10)

        # Initialise state
        self.state = None
        self.blinking_task = None
        self.update_state('ready')

    def update_state(self, state):
        """Update the UI based on the current state."""
        if self.state == 'ready' and self.blinking_task:
            self.after_cancel(self.blinking_task)  # Stop previous blinking task

        self.state = state

        if state == 'done':
            self.label.config(text='Done!', bg='white')
            self.progress.config(value=100)
            self.set_progressbar_color('green')
            self.commit_button.config(
                    state='normal', bg='green', fg='white', text='Commit'
            )

        elif state == 'ready':
            self.label.config(text='Ready!', bg='white')
            self.commit_button.config(
                    state='normal', bg='green', fg='white', text='Commit'
            )
            self.blink_progressbar('yellow')

        elif state == 'locked':
            if self.blinking_task:
                self.after_cancel(self.blinking_task)  # Stop blinking if active
            self.label.config(text='Locked', bg='white')
            self.progress.config(value=100)
            self.set_progressbar_color('red')
            self.commit_button.config(
                    state='disabled', bg='red', fg='white', text='Locked'
            )

    def set_progressbar_color(self, color):
        """Set the progress bar color."""
        style = ttk.Style()
        style.theme_use('default')
        style.configure('green.Horizontal.TProgressbar', background='green')
        style.configure('yellow.Horizontal.TProgressbar', background='yellow')
        style.configure('red.Horizontal.TProgressbar', background='red')
        self.progress.config(style=f'{color}.Horizontal.TProgressbar')

    def blink_progressbar(self, color):
        """Blink the progress bar between full and empty."""
        def toggle():
            if self.state == 'ready':
                full = self.progress['value'] == 100
                self.progress['value'] = 0 if full else 100
                self.set_progressbar_color(color)
                self.blinking_task = self.after(500, toggle)

        toggle()

    def on_commit(self):
        """Simulate committing an action."""
        if self.state == 'ready':
            self.update_state('done')

# Main tkinter window
root = tk.Tk()
root.title('Feedback UI')

# Feedback UI instance
feedback_ui = FeedbackUI(root, bg='white')
feedback_ui.pack(padx=20, pady=20)

# Buttons to simulate state changes (for testing)
for state in ('ready', 'done', 'locked'):
    tk.Button(
            root, text = f'Set {state.title()}',
            command = lambda value = state: feedback_ui.update_state(value)
    ).pack(pady = 5)

root.mainloop()
