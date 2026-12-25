"""
Define common utility expressions relevant to various parts of the codebase
including metaprogramming techniques, `tkinter` helpers and other shared
logic.
"""

from contextlib import contextmanager
import functools
import logging

import numpy as np

from constants import ConstantsShared


### Meta expressions ###


@contextmanager
def file_context(filepath, mode):
    """
    Context manager for safely opening a file.

    Args
    ----
    filepath (str):
        Path name for the file to open.
    mode (str):
        Mode in which to open the file, e.g., `'r'`, `'w'`, etc.

    Yields
    ------
    f (IO):
        File object, if successfully opened.
    """
    try:
        with open(filepath, mode) as f:
            yield f
    except OSError:
        logging.critical(
                f'Failed to open file "{filepath}" in mode "{mode}".'
        )
        raise


def one_time_message(message):
    """
    Format a one-time notification message.

    Args
    ----
    message (str):
        Original message.

    Returns
    -------
    str:
        Input string with an appended notice announcing its single-use
        nature.
    """
    return f'{message} (This message shall be shown only once.)'


class RunOnce:
    """
    Decorator class that ensures a function or method can only be called
    once.

    This class is used to "wrap" a function or method, so that, after it
    is called the first time, any further calls do nothing (viz., the
    expression does not run again). This wrapping works for both standalone
    functions and methods belonging to a class.

    Attributes
    ----------
    func (callable):
        Function or method that is to be wrapped by this decorator.
    has_run (bool):
        Flag indicating whether the callable object has been run.

    Example
    -------
    @RunOnce
    def my_function():
        print('This will only print once!')

    my_function()  # prints: This will only print once!
    my_function()  # does nothing
    """
    def __init__(self, func):
        """
        Initialise the decorator and set up the callable expression that is
        to be wrapped.

        Args
        ----
        func (callable):
            Callable expression that is to be wrapped by the decorator.
        """
        functools.update_wrapper(self, func)
        self.func = func
        self.has_run = False

    def __call__(self, *args, **kwargs):
        """
        Execute the wrapped expression, but only the first time it is
        called (viz., enforce single use).

        Returns
        -------
        Result of the expression the first time that it is called, or None
            if the expression has already been called.
        """
        if not self.has_run:
            self.has_run = True
            return self.func(*args, **kwargs)

    def __get__(self, instance, owner):
        """
        Support for using the decorator with methods inside of a class.

        Args
        ----
        instance (object):
            Specific instance of the class to which the method belongs.
        owner (type):
            Class to which the method belongs (not used directly, but is
            required for proper functioning with Python's descriptor
            protocol).

        Returns
        -------
        callable:
            An expression that behaves like the wrapped method, but which
            only allows for it to run once per instance of the class.

        Example
        -------
        class MyClass:
            @RunOnce
            def my_method(self):
                print('This method will only print once!')

        obj1 = MyClass()
        obj2 = MyClass()

        obj1.my_method()  # prints: This method will only print once!
        obj1.my_method()  # does nothing
        obj2.my_method()  # prints once for obj2
        """
        if instance is None:
            return self
        return functools.partial(self._method_call, instance)

    def _method_call(self, instance, *args, **kwargs):
        """
        Execute a method in a class, but only once per instance of the
        class.

        Args
        ----
        instance (object):
            Instance of the class from which the method is being called.

        Returns
        -------
        Result of the method the first time that it is called, or None
            if the expression has already been called.
        """
        flag_name = f'_{self.func.__name__}_has_run'
        if not getattr(instance, flag_name, False):
            setattr(instance, flag_name, True)
            return self.func(instance, *args, **kwargs)

    def reset(self, instance):
        """
        Reset the flag so that the expression can be run again.

        Args
        ----
        instance (object):
            Instance of the class whose method's flag should be reset.
        """
        flag_name = f'_{self.func.__name__}_has_run'
        setattr(instance, flag_name, False)


### `tkinter` helpers ###


def configure_widget(widget, attribute, new_value):
    """
    Helper method for configuring a widget's attribute only when necessary.

    Args
    ----
    widget (tkinter.Widget):
        Widget whose attribute is being configured.
    attribute (str):
        Internal attribute of the widget.
    new_value (str):
        New value for the widget's attribute.
    """
    if widget[attribute] != new_value:
        widget[attribute] = new_value


### Shared logic ###


class StateVariables:
    """Instantiate the canonical waveform arrays."""
    def __init__(self, time_interval=ConstantsShared.TIME_INTERVAL):
        """
        Initialise the BT- and BP-waveform objects.

        Args
        ----
        time_interval (list):
            Time interval, in ms, over which the PPS operate.
        """
        min_time, max_time = time_interval

        self.bt_wave = np.array([[min_time, 0.], [max_time, 0.]])
        self.bp_wave = np.array([[min_time, 0.], [max_time, 0.]])


# End
