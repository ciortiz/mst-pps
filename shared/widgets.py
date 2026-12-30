"""Custom Tk and ttk widgets with grid management."""

import logging
import tkinter as tk
from tkinter import ttk


class GridWidget:
    """Extract grid options before passing widget options to ttk."""
    focus_on_click = False

    def __init__(self, master, **kwargs):
        grid_args = {key: kwargs.pop(key) for key in [
                'row', 'column', 'padx', 'pady', 'ipadx', 'ipady',
                'sticky', 'columnspan', 'rowspan'
        ] if key in kwargs}
        super().__init__(master, **kwargs)
        self.grid(**grid_args)
        if self.focus_on_click:
            self.bind('<Button>', lambda event: self.focus_set())


class Button(GridWidget, ttk.Button):
    """Custom `ttk.Button` with grid management."""


class Combobox(GridWidget, ttk.Combobox):
    """Custom `ttk.Combobox` with grid management."""


class Frame(GridWidget, ttk.Frame):
    """Custom `ttk.Frame` with grid management."""
    focus_on_click = True


class LabelFrame(GridWidget, ttk.LabelFrame):
    """Custom `ttk.LabelFrame` with grid management."""
    focus_on_click = True


class Label(GridWidget, ttk.Label):
    """Custom `ttk.Label` with grid management."""
    focus_on_click = True


class Notice(Label):
    """Reserve space for validation feedback only while it is visible."""
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        if not self['text']:
            self.grid_remove()

    def configure(self, cnf = None, **kwargs):
        result = super().configure(cnf, **kwargs)
        if 'text' in kwargs:
            if kwargs['text']:
                self.grid()
            else:
                self.grid_remove()
        return result


class Notebook(GridWidget, ttk.Notebook):
    """Custom `ttk.Notebook` with grid management."""
    focus_on_click = True


class Progressbar(GridWidget, ttk.Progressbar):
    """Custom `ttk.Progressbar` with grid management."""


class Scrollbar(GridWidget, ttk.Scrollbar):
    """Custom `ttk.Scrollbar` with grid management."""


class Separator(GridWidget, ttk.Separator):
    """Custom `ttk.Separator` with grid management."""
    focus_on_click = True


class FloatValidatedEntry(ttk.Entry):
    """Custom entry widget with built-in float validation."""
    def __init__(self, master, is_absolute = False, **kwargs):
        """
        Initialise a `ttk.Entry` widget with an immediately configured
        `grid` management, and register float validation.

        Args
        ----
        master (tkinter.Widget):
            Parent widget.
        is_absolute (bool):
            Flag identifying the entry value as an expected absolute value
            (true) or not (false).
        **kwargs:
            Additional keyword arguments inherited from the superclass
            `ttk.Entry`.
        """
        self.is_absolute = is_absolute

        # Extract `grid`-related args and apply the `grid` method
        grid_args = {key: kwargs.pop(key) for key in [
                'row', 'column', 'padx', 'pady', 'ipadx', 'ipady', 'sticky'
        ] if key in kwargs}
        super().__init__(master, style = 'Valid.TEntry', **kwargs)
        self.grid(**grid_args)

        vcmd = (self.register(self.float_validator), '%P')
        self.configure(validate = 'key', validatecommand = vcmd)

    def replace_value(self, value):
        """Update the displayed number, including any linked Tk variable."""
        variable = self.cget('textvariable')
        if variable:
            self.setvar(str(variable), value)
        else:
            self.delete(0, 'end')
            self.insert(0, str(value))

    def float_validator(self, proposal):
        """
        Validate the proposed value against the float type.

        Args
        ----
        proposal (str):
            Entry value featuring keypress changes by the user.

        Returns
        -------
        bool:
            True if the entry value is float-able, otherwise false.

        """
        # Allow symbols associated with numbers
        if proposal in ['', '.']:
            return True
        if proposal in ['-', '-.']:
            if not self.is_absolute:
                return True
            return False

        # Disallow empty spaces
        if ' ' in proposal:
            return False

        # Otherwise, only accept float types
        try:
            float_proposal = float(proposal)
            if float_proposal < 0 and self.is_absolute:
                return False
            return True
        except ValueError:
            return False


class Text(tk.Text):
    """
    Custom class for instantiating a `tkinter.Text` widget.

    Attributes
    ----------
    colors (dict):
        Color palette defined by the `Styler` instance.
    validation (str):
        Record of the validation state of the text widget. This class
        particularly does not contain validation logic, and so herein
        `validation` is strictly always `'success'`.
    """
    def __init__(self, master, styler, **kwargs):
        """
        Initialise a `tkinter.Text` widget with an immediately configured
        `grid` management and configured cosmetic properties.

        Args
        ----
        master (tkinter.Widget):
            Parent widget.
        styler (Styler):
            Instance of the custom `ttk.Style` class.
        **kwargs:
            Additional keyword arguments inherited from the superclass
            `tkinter.Text`.
        """
        self.colors = styler.colors
        self.validation = 'success'  # record of validation outcome
        self.accent = ('black' if kwargs.get('state') == 'disabled'
                else self.colors['primary'])

        # Extract `grid`-related args and apply the `grid` method
        grid_args = {key: kwargs.pop(key) for key in [
                'row', 'column', 'padx', 'pady', 'ipadx', 'ipady', 'sticky'
        ] if key in kwargs}
        super().__init__(master, width = 16, height = 10, **kwargs)
        self.grid(**grid_args)

        self.configure(
                background = self.colors['input bg'],
                selectbackground = self.colors['select bg'],
                foreground = self.colors['input fg'],
                selectforeground = self.colors['select fg'],
                highlightbackground = self.colors['border'],
                highlightcolor = self.accent,
                borderwidth = 1.0,
                highlightthickness = 1.0,
                relief = 'flat',
                font = styler.custom_default_font,
                padx = 2,
                pady = 1,
                setgrid = True,
                takefocus = 1
        )

        self.bind('<Enter>', self.on_hover)
        self.bind('<Leave>', self.off_hover)
        self.bind('<FocusIn>', self.on_focus_in)
        self.bind('<FocusOut>', self.on_focus_out)

    def on_hover(self, event):
        """
        Highlight the text border when the mouse cursor enters the widget.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        if self.validation == 'success':
            self.configure(highlightbackground = self.accent)

    def off_hover(self, event):
        """
        Un-highlight the text border when the mouse cursor leaves the
        widget.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        if self.validation == 'success':
            self.configure(highlightbackground = self.colors['border'])

    def on_focus_in(self, event):
        """
        Apply a thick highlight on the text border when the widget is
        focused on.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        # Borrow the flat border's pixel to keep the widget size fixed.
        color = self.accent
        if self.validation != 'success':
            color = self.colors['danger']
        self.configure(
                highlightcolor = color,
                highlightthickness = 2, borderwidth = 0
        )

    def on_focus_out(self, event):
        """
        Remove the thick highlight from the text border when the widget
        loses focus.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        self.configure(highlightthickness = 1, borderwidth = 1)
        if self.validation == 'success':
            self.configure(highlightbackground = self.colors['border'])


### New widgets are created using `tkinter.Canvas` ###


class Checkbutton(tk.Frame):
    """
    Custom check-button widget.

    Notes
    -----
    Widget is made up of a canvas object and label packaged inside of a
        frame.
    `tkinter` has a built-in `ttk.Checkbutton` widget, whose cosmetic
        features are constrained by the base themes. A custom widget is
        used to provide complete cosmetic flexibility.
    """
    def __init__(
            self,
            master,
            styler,
            text = None,
            on_color = None,
            frame_color = None,
            state = 1,
            command = None,
            **kwargs
    ):
        """
        Initialise objects that make up the check button, and bind methods.

        Args
        ----
        master (tkinter.Widget):
            Parent widget.
        styler (Styler):
            Instance of the custom `ttk.Style` class.
        text (str or tkinter.StringVar):
            Label content.
        on_color (str):
            Color of the checkbox and label while in the 'ON' state.
        frame_color (str):
            Background color of the canvas, label and frame.
        state (int):
            Start state of the check button.
        command (callable):
            Callable executed when the check button is pressed.
        **kwargs:
            Additional keyword arguments inherited from the superclass
            `tkinter.Frame`.
        """
        self.colors = styler.colors
        self.on_color = on_color or self.colors['primary']
        self.frame_highlight = '#81B5EE'
        self.frame_color = frame_color or self.colors['secondary bg']
        self._state = state
        self.command = command

        # Extract `grid`-related args and apply the `grid` method
        grid_args = {key: kwargs.pop(key) for key in [
                'row', 'column', 'padx', 'pady', 'ipadx', 'ipady', 'sticky'
        ] if key in kwargs}
        super().__init__(master, background = self.frame_color, **kwargs)
        self.grid(**grid_args)

        self.init_canvas()
        self.init_label(text)

        self.bind('<Enter>', self.on_hover)
        self.bind('<Leave>', self.off_hover)
        self.canvas.bind('<Configure>', self.resize)
        self.bind('<Button>', self.toggle)
        self.canvas.bind('<Button>', self.toggle)
        self.label.bind('<Button>', self.toggle)

    def init_canvas(self):
        """Initialise the canvas objects (sans any dimensions, for now)."""
        self.canvas = tk.Canvas(
                self,
                background = self.frame_color,
                borderwidth = 0,
                highlightthickness = 0,
                width = 15,
                height = 15
        )
        self.canvas.grid(row = 0, column = 0, padx = (0, 3), sticky = 'w')

        fill = self.on_color if self.state else self.frame_color
        outline = self.on_color if self.state else self.colors['border']
        self.checkbox = self.canvas.create_rectangle(
                (0, 0, 0, 0),
                width = 1,
                fill=fill,
                outline=outline
        )

        self.checkmark = self.canvas.create_line(
                (0, 0, 0, 0),
                width = 2,
                fill = '#FFFFFF',
                state = 'normal' if self.state else 'hidden'
        )

    def init_label(self, text):
        """
        Initialise the label widget.

        Args
        ----
        text (str or tkinter.StringVar):
            Label content.
        """
        fg = self.on_color if self.state else self.colors['primary fg']
        self.label = Label(
                self,
                background = self.frame_color,
                foreground = fg
        )
        if isinstance(text, tk.StringVar):
            self.label.configure(textvariable = text)
        else:
            self.label.configure(text=text)
        self.label.grid(row = 0, column = 1, padx = (3, 0), sticky = 'w')

    def on_hover(self, event):
        """
        Highlight the frame when the mouse cursor enters the frame area.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        highlight = self.frame_highlight
        self._update_background(highlight)
        if not self.state:
            self.canvas.itemconfig(self.checkbox, fill = highlight)

    def off_hover(self, event):
        """
        Un-highlight the frame when the mouse cursor leaves the frame area.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        shade = self.frame_color
        self._update_background(shade)
        if not self.state:
            self.canvas.itemconfig(self.checkbox, fill = shade)

    def _update_background(self, color):
        """
        Helper method for updating the color of background components.

        Args
        ----
        color (str):
            Color to which to set background components.
        """
        self.configure(background = color)
        self.canvas.configure(background = color)
        self.label.configure(background = color)

    def resize(self, event):
        """
        When the canvas is resized, resize the check button relative to the
        canvas size (effectively also, give dimensions to canvas objects).

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        self.canvas.coords(
                self.checkbox, (
                        event.width // 10, event.height // 10,
                        9 * event.width // 10, 9 * event.height // 10
                )
        )
        self.canvas.coords(
                self.checkmark, (
                        event.width // 4, 11 * event.height // 20,
                        9 * event.width // 20, 3 * event.height // 4,
                        3 * event.width // 4, event.height // 4
                )
        )

    def toggle(self, event = None):
        """
        Flip the button's state and update attributes.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        self.state = 1 if self.state == 0 else 0

        # Enforce interface highlight after a toggle with cursor hovering
        if event is not None:
            loc = self.canvas.winfo_containing(event.x_root, event.y_root)
            if loc == self.canvas:
                self.on_hover(event)

    def update(self):
        """
        Configure the appearance of the widget based on the state of the
        check button. Then, execute the command.
        """
        if self.state:
            fill = self.on_color
            outline = self.on_color
            state = 'normal'
            foreground = self.on_color
        else:
            fill = self.frame_color
            outline = self.colors['border']
            state = 'hidden'
            foreground = self.colors['primary fg']

        self.canvas.itemconfig(self.checkbox, fill=fill, outline=outline)
        self.canvas.itemconfig(self.checkmark, state=state)
        self.label.configure(foreground=foreground)

        if callable(self.command):
            self.command()

    @property
    def state(self):
        """Getter for `state`."""
        return self._state

    @state.setter
    def state(self, value):
        """
        Setter for `state`.

        Args
        ----
        value (int):
            Value to which to set the `state` attribute.
        """
        if isinstance(value, bool):
            value = int(value)
        elif value not in (0, 1):
            logging.critical(
                    'Check-button states must be either `0`, `1`, `True`'
                    ' or `False`.'
            )
            raise ValueError

        self._state = value
        self.update()


class Togglebutton(tk.Frame):
    """
    Custom toggle-button widget.

    Notes
    -----
    Widget is made up of a canvas object and label packaged inside of a
        frame.
    """
    def __init__(
            self,
            master,
            styler,
            text = None,
            off_color = None,
            on_color = None,
            frame_color = None,
            state = 0,
            command = None,
            **kwargs
    ):
        """
        Initialise objects that make up the toggle button, and bind
        methods.

        Args
        ----
        master (tkinter.Widget):
            Parent widget.
        styler (Styler):
            Instance of the custom `ttk.Style` class.
        text (str or tkinter.StringVar):
            Label content.
        off_color (str):
            Color of the slider track while in the 'OFF' state.
        on_color (str):
            Color of the slider track while in the 'ON' state.
        frame_color (str):
            Background color of the canvas, label and frame.
        state (int):
            Start state of the toggle button.
        command (callable):
            Callable executed when the toggle button is pressed.
        **kwargs:
            Additional keyword arguments inherited from the superclass
            `tkinter.Frame`.
        """
        self.colors = styler.colors
        self.off_color = off_color or self.colors['secondary']
        self.off_shadow = '#646667'
        self.on_color = on_color or self.colors['primary']
        self.on_shadow = '#1867BE'
        self.frame_color = frame_color or self.colors['secondary bg']
        self.ON_x = 0
        self.OFF_x = 0
        self.y_center = 0
        self._state = state
        self.command = command
        self.button_width = 1

        # Extract `grid`-related args and apply the `grid` method
        grid_args = {key: kwargs.pop(key) for key in [
                'row', 'column', 'padx', 'pady', 'ipadx', 'ipady', 'sticky'
        ] if key in kwargs}
        super().__init__(master, background = self.frame_color, **kwargs)
        self.grid(**grid_args)

        self.init_label(text)
        self.init_canvas()

        self.canvas.bind('<Enter>', self.on_hover)
        self.canvas.bind('<Leave>', self.off_hover)
        self.canvas.bind('<Configure>', self.resize)
        self.canvas.bind('<Button>', self.toggle)

    def init_canvas(self):
        """Initialise the canvas objects (sans any dimensions, for now)."""
        self.canvas = tk.Canvas(
                self,
                background = self.frame_color,
                borderwidth = 0,
                highlightthickness = 0,
                width = 40,
                height = 25
        )
        self.canvas.grid(row = 0, column = 1, padx = (3, 0), sticky = 'e')

        fill = self.on_color if self.state else self.off_color
        outline = self.on_shadow if self.state else self.off_shadow
        self.slider_track = self.canvas.create_rectangle(
                (0, 0, 0, 0),
                width = 1,
                fill=fill,
                outline=outline
        )
        self.button = self.canvas.create_rectangle(
                (0, 0, 0, 0),
                width = self.button_width,
                fill = '#FFFFFF',
                outline = '#CCCCCC'
        )

    def init_label(self, text):
        """
        Initialise the label widget.

        Args
        ----
        text (str or tkinter.StringVar):
            Label content.
        """
        self.label = Label(
                self,
                background = self.frame_color,
                foreground = self.colors['primary fg']
        )
        if isinstance(text, tk.StringVar):
            self.label.configure(textvariable = text)
        else:
            self.label.configure(text=text)
        self.label.grid(row = 0, column = 0, padx = (0, 3), sticky = 'e')

    def on_hover(self, event):
        """
        Highlight the slider track when the mouse cursor enters the canvas.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        fill = self.on_shadow if self.state else self.off_shadow
        self.canvas.itemconfig(self.slider_track, fill=fill)

    def off_hover(self, event):
        """
        Un-highlight the slider track when the mouse cursor leaves the
        canvas.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        fill = self.on_color if self.state else self.off_color
        self.canvas.itemconfig(self.slider_track, fill=fill)

    def resize(self, event):
        """
        When the canvas is resized, resize the toggle button relative to
        the canvas size (effectively also, give dimensions to canvas
        objects).

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        self.canvas.coords(self.slider_track, (
                event.width // 10, event.height // 5,
                9 * event.width // 10, 4 * event.height // 5
        ))

        # Variables associated with the sizing and placement of the button
        self.side = 2 * min(event.width, event.height) // 5
        total_side_length = self.side + 2 * self.button_width
        self.OFF_x = 3 * event.width // 20
        self.ON_x = (17 * event.width // 20) - total_side_length
        self.y_center = (event.height // 2) - (self.side // 2)

        # Size and place the button
        self.canvas.coords(self.button, (0, 0, self.side, self.side))
        x_position = self.ON_x if self.state else self.OFF_x
        self.canvas.moveto(self.button, x_position, self.y_center)

    def toggle(self, event = None):
        """
        Flip the button's state and update attributes.

        Args
        ----
        event (tkinter.Event):
            Event on which to be executed.
        """
        self.state = 1 if self.state == 0 else 0

        # Enforce interface highlight after a toggle with cursor hovering
        if event is not None:
            loc = self.canvas.winfo_containing(event.x_root, event.y_root)
            if loc == self.canvas:
                self.on_hover(event)

    def update(self):
        """
        Configure the appearance of the widget based on the state of the
        toggle button. Then, execute the command.
        """
        if self.state:
            x_position = self.ON_x
            fill = self.on_color
        else:
            x_position = self.OFF_x
            fill = self.off_color

        self.canvas.moveto(self.button, x_position, self.y_center)
        self.canvas.itemconfig(self.slider_track, fill=fill)

        if callable(self.command):
            self.command()

    @property
    def state(self):
        """Getter for `state`."""
        return self._state

    @state.setter
    def state(self, value):
        """
        Setter for `state`.

        Args
        ----
        value (int):
            Value to which to set the `state` attribute.
        """
        if isinstance(value, bool):
            value = int(value)
        elif value not in (0, 1):
            logging.critical(
                    'Toggle-button states must be either `0`, `1`, `True`'
                    ' or `False`.'
            )
            raise ValueError

        self._state = value
        self.update()


# End
