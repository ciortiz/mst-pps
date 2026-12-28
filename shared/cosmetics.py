"""
Boilerplate for cosmetic customisations of `tkinter` and `ttk` objects.
"""

import tkinter as tk
from tkinter import font
from tkinter import ttk

from shared.widgets import (
        Button as Button,
        Checkbutton as Checkbutton,
        Combobox as Combobox,
        FloatValidatedEntry as FloatValidatedEntry,
        Frame as Frame,
        Label as Label,
        LabelFrame as LabelFrame,
        Notebook as Notebook,
        Notice as Notice,
        Progressbar as Progressbar,
        Scrollbar as Scrollbar,
        Separator as Separator,
        Text as Text,
        Togglebutton as Togglebutton,
)


def resize_grid(widget, column_weight = 3, row_weight = 3):
    """
    Configure the relative resizing weights for all grid cells of a widget.

    Args
    ----
    widget (tkinter.Widget):
        Widget for which to configure grid weights.
    column_weight, row_weight (int):
        Relative scaling for pixels of a column and row, respectively,
        during the resizing of a widget.
    """
    columns, rows = widget.grid_size()
    for column in range(columns):
        widget.grid_columnconfigure(column, weight = column_weight)
    for row in range(rows):
        widget.grid_rowconfigure(row, weight = row_weight)


class Styler(ttk.Style):
    """Custom `ttk.Style` configurations."""
    def __init__(self, color_palette):
        """
        Initialise `ttk` style and layout configurations, and define
        custom fonts and a custom color palette.

        Args
        ----
        color_palette (dict):
            Color palette for `tkinter` and `ttk` widgets. The dictionary
            must map:
                'success',
                'success highlight',
                'success shadow',
                'success disabled',
                'primary',
                'primary highlight',
                'primary shadow',
                'secondary',
                'secondary highlight',
                'secondary shadow',
                'warning',
                'warning shadow',
                'danger',
                'danger shadow',
                'danger disabled',
                'dark',
                'dynamic info',
                'static info',
                'primary bg',
                'primary fg',
                'disabled primary fg',
                'secondary bg',
                'secondary fg',
                'disabled secondary fg',
                'input bg',
                'disabled input bg',
                'input fg',
                'disabled input fg',
                'select bg',
                'select fg',
                'border';
            to hexadecimal color codes.
        """
        self.colors = color_palette

        super().__init__()

        ### Fonts ###

        self.custom_default_font = font.Font(
                family = 'helvetica', name = 'custom default',
                size = 10
        )
        self.important_font = font.Font(
                family = 'helvetica', name = 'important',
                size = 11, weight = 'bold'
        )
        self.buttons_font = font.Font(
                family = 'helvetica', name = 'buttons',
                size = 10, weight = 'bold'
        )
        self.big_button_font = font.Font(
                family = 'helvetica', name = 'big button',
                size = 12, weight = 'bold'
        )
        self.small_font = font.Font(
                family = 'helvetica', name = 'small',
                size = 9, weight = 'bold'
        )

        ### Theme creation (widget styling) ###

        self.theme_create(
                'custom theme', parent = 'clam',
                settings = _theme_settings(self.colors)
        )
        self.theme_use('custom theme')
        self.configure(
                'Small.Solid.Secondary.TButton',
                font = 'small', padding = (6, 2)
        )
        for color in ('Primary', 'Secondary'):
            self.configure(
                    f'Template.Solid.{color}.TButton',
                    font = ('helvetica', 9, 'bold'), padding = (8, 4)
            )
        self.configure('Rule.TFrame', background = self.colors['border'])
        self.configure('Advanced.TFrame', background = self.colors['secondary'])

        ### Layout reconfigurations ###

        for style, prefix, options in (
                ('TButton', 'Button', {'sticky': 'nswe'}),
                ('TNotebook.Tab', 'Notebook', {'side': 'top', 'sticky': ''})
        ):
            label = (f'{prefix}.label', options)
            padding = (f'{prefix}.padding', {
                    'sticky': 'nswe', 'children': [label]
            })
            outer = 'Button.border' if style == 'TButton' else 'Notebook.tab'
            self.layout(style, [(outer, {
                    'sticky': 'nswe', 'children': [padding]
            })])

        for name in ('Loading', 'Locked', 'Success', 'Warning'):
            self.layout(
                    f'Horizontal.{name}.TProgressbar',
                    self.layout('Horizontal.TProgressbar')
            )

    ### `tkinter` widget configurations ###

    def menu(self, master, font):
        """
        Create a pre-configured `tkinter.Menu` widget.

        Args
        ----
        master (tkinter.Widget):
            Parent widget.
        font (str):
            Custom font styling for the menu label.

        Returns
        -------
        menu (tkinter.Menu):
            Reference to the customised menu.
        """
        menu = tk.Menu(
                master,
                background = self.colors['dark'],
                activebackground = self.colors['primary bg'],
                foreground = self.colors['secondary fg'],
                activeforeground = self.colors['primary fg'],
                font = font
        )
        return menu


def _theme_settings(colors):
    """Build the widget style definitions from the application palette."""
    settings = {}

    settings['Primary.TFrame'] = {
            'configure': {
                    'background': colors['primary bg'],
                    'borderwidth': 0,
                    'relief': 'flat',
            },
    }
    settings['Secondary.TFrame'] = {
            'configure': {
                    'background': colors['secondary bg'],
                    'borderwidth': 0,
                    'relief': 'flat',
            },
    }
    for name in ('Primary', 'Secondary'):
        background = colors[f'{name.lower()} bg']
        settings[f'Border.{name}.TFrame'] = {
                'configure': {
                        'background': background,
                        'darkcolor': background,
                        'lightcolor': background,
                        'bordercolor': colors['border'],
                        'borderwidth': 1.0,
                        'relief': 'groove',
                },
        }
    settings['Secondary.TLabelframe'] = {
            'configure': {
                    'background': colors['secondary bg'],
                    'darkcolor': colors['secondary bg'],
                    'lightcolor': colors['secondary bg'],
                    'bordercolor': colors['border'],
                    'borderwidth': 1.0,
                    'relief': 'groove',
                    'labeloutside': False,
            },
    }
    settings['Secondary.TLabelframe.Label'] = {
            'configure': {
                    'background': colors['secondary bg'],
                    'foreground': colors['primary fg'],
                    'font': 'important',
            },
    }
    settings['Primary.TLabel'] = {
            'configure': {
                    'background': colors['primary bg'],
                    'foreground': colors['primary fg'],
                    'font': 'custom default',
            },
    }
    settings['Secondary.TLabel'] = {
            'configure': {
                    'background': colors['secondary bg'],
                    'foreground': colors['primary fg'],
                    'font': 'custom default',
            },
    }
    settings['Primary.Important.TLabel'] = {
            'configure': {
                    'background': colors['primary bg'],
                    'foreground': colors['primary fg'],
                    'font': 'important',
            },
    }
    settings['Secondary.Important.TLabel'] = {
            'configure': {
                    'background': colors['secondary bg'],
                    'foreground': colors['primary fg'],
                    'font': 'important',
            },
    }
    settings['Primary.Dynamic.TLabel'] = {
            'configure': {
                    'background': colors['primary bg'],
                    'foreground': colors['dynamic info'],
                    'font': 'important',
            },
    }
    settings['Secondary.Dynamic.TLabel'] = {
            'configure': {
                    'background': colors['secondary bg'],
                    'foreground': colors['dynamic info'],
                    'font': 'important',
            },
    }
    settings['Primary.Static.TLabel'] = {
            'configure': {
                    'background': colors['primary bg'],
                    'foreground': colors['static info'],
                    'font': 'important',
            },
    }
    settings['Secondary.Static.TLabel'] = {
            'configure': {
                    'background': colors['secondary bg'],
                    'foreground': colors['static info'],
                    'font': 'important',
            },
    }
    settings['Primary.Warning.TLabel'] = {
            'configure': {
                    'background': colors['primary bg'],
                    'foreground': colors['warning shadow'],
                    'font': 'important',
            },
    }
    settings['Secondary.Warning.TLabel'] = {
            'configure': {
                    'background': colors['secondary bg'],
                    'foreground': colors['warning shadow'],
                    'font': 'important',
            },
    }
    settings['Primary.Danger.TLabel'] = {
            'configure': {
                    'background': colors['primary bg'],
                    'foreground': colors['danger'],
                    'font': 'important',
            },
    }
    settings['Secondary.Danger.TLabel'] = {
            'configure': {
                    'background': colors['secondary bg'],
                    'foreground': colors['danger'],
                    'font': 'important',
            },
    }
    settings['Success.TButton'] = {
            'configure': {
                    'background': colors['success'],
                    'darkcolor': colors['success'],
                    'lightcolor': colors['success'],
                    'foreground': colors['secondary fg'],
                    'bordercolor': colors['success shadow'],
                    'borderwidth': 1.0,
                    'relief': 'raised',
                    'font': 'big button',
                    'padding': (20, 10),
                    'anchor': 'center',
            },
            'map': {
                    'background': [
                            ('disabled', colors['success disabled']),
                            ('!active !pressed !disabled', colors['success']),
                            (
                                    'active !pressed !disabled',
                                    colors['success highlight']
                            ),
                            ('pressed !disabled', colors['success shadow']),
                    ],
                    'darkcolor': [
                            ('disabled', colors['success disabled']),
                            ('!active !pressed !disabled', colors['success']),
                            (
                                    'active !pressed !disabled',
                                    colors['success highlight']
                            ),
                            ('pressed !disabled', colors['success highlight']),
                    ],
                    'lightcolor': [
                            ('disabled', colors['success disabled']),
                            ('!active !pressed !disabled', colors['success']),
                            (
                                    'active !pressed !disabled',
                                    colors['success highlight']
                            ),
                            ('pressed !disabled', colors['success highlight']),
                    ],
                    'foreground': [
                            ('disabled', colors['disabled secondary fg']),
                            ('!disabled', colors['secondary fg']),
                    ],
                    'bordercolor': [
                            ('disabled', colors['success shadow']),
                            ('!pressed !disabled', colors['success shadow']),
                            ('pressed !disabled', colors['success highlight']),
                    ],
                    'relief': [
                            ('disabled', 'flat'),
                            ('!pressed !disabled', 'raised'),
                            ('pressed !disabled', 'solid'),
                    ],
            },
    }
    settings['Locked.Danger.TButton'] = {
            'configure': {
                    'background': colors['danger disabled'],
                    'darkcolor': colors['danger disabled'],
                    'lightcolor': colors['danger disabled'],
                    'foreground': colors['disabled secondary fg'],
                    'bordercolor': colors['danger disabled'],
                    'borderwidth': 1.0,
                    'relief': 'flat',
                    'font': 'big button',
                    'padding': (20, 10),
                    'anchor': 'center',
            },
            'map': {
                    'background': [
                            ('disabled', colors['danger disabled']),
                    ],
                    'darkcolor': [
                            ('disabled', colors['danger disabled']),
                    ],
                    'lightcolor': [
                            ('disabled', colors['danger disabled']),
                    ],
                    'foreground': [
                            ('disabled', colors['disabled secondary fg']),
                    ],
                    'bordercolor': [
                            ('disabled', colors['danger disabled']),
                    ],
                    'relief': [
                            ('disabled', 'flat'),
                    ],
            },
    }
    settings['Solid.Primary.TButton'] = {
            'configure': {
                    'background': colors['primary'],
                    'darkcolor': colors['primary'],
                    'lightcolor': colors['primary'],
                    'foreground': colors['secondary fg'],
                    'bordercolor': colors['primary shadow'],
                    'borderwidth': 1.0,
                    'relief': 'raised',
                    'font': 'buttons',
                    'padding': (10, 5),
                    'anchor': 'center',
            },
            'map': {
                    'background': [
                            ('disabled', colors['primary highlight']),
                            ('!active !pressed !disabled', colors['primary']),
                            (
                                    'active !pressed !disabled',
                                    colors['primary shadow']
                            ),
                            ('pressed !disabled', colors['primary shadow']),
                    ],
                    'darkcolor': [
                            ('disabled', colors['primary highlight']),
                            ('!active !pressed !disabled', colors['primary']),
                            (
                                    'active !pressed !disabled',
                                    colors['primary shadow']
                            ),
                            ('pressed !disabled', colors['primary highlight']),
                    ],
                    'lightcolor': [
                            ('disabled', colors['primary highlight']),
                            ('!active !pressed !disabled', colors['primary']),
                            (
                                    'active !pressed !disabled',
                                    colors['primary shadow']
                            ),
                            ('pressed !disabled', colors['primary highlight']),
                    ],
                    'foreground': [
                            ('disabled', colors['disabled secondary fg']),
                            ('!disabled', colors['secondary fg']),
                    ],
                    'bordercolor': [
                            ('disabled', colors['primary highlight']),
                            ('!pressed !disabled', colors['primary shadow']),
                            ('pressed !disabled', colors['primary highlight']),
                    ],
                    'relief': [
                            ('disabled', 'flat'),
                            ('!pressed !disabled', 'raised'),
                            ('pressed !disabled', 'solid'),
                    ],
            },
    }
    fill = [
            ('disabled', colors['secondary bg']),
            ('pressed', colors['danger shadow']),
            ('active', colors['danger']),
            ('focus', colors['danger'])
    ]
    settings['Outlined.Danger.TButton'] = {
            'configure': {
                    'background': colors['secondary bg'],
                    'darkcolor': colors['secondary bg'],
                    'lightcolor': colors['secondary bg'],
                    'foreground': colors['danger'],
                    'bordercolor': colors['danger'],
                    'borderwidth': 1.0,
                    'relief': 'raised',
                    'font': 'buttons',
                    'padding': (10, 5),
                    'anchor': 'center',
            },
            'map': {
                    'background': fill,
                    'darkcolor': fill,
                    'lightcolor': fill,
                    'foreground': [
                            ('disabled', colors['danger disabled']),
                            ('pressed', colors['secondary fg']),
                            ('active', colors['secondary fg']),
                            ('focus', colors['secondary fg'])
                    ],
                    'bordercolor': [('disabled', colors['danger disabled'])]
            }
    }
    settings['Solid.Secondary.TButton'] = {
            'configure': {
                    'background': colors['secondary'],
                    'darkcolor': colors['secondary'],
                    'lightcolor': colors['secondary'],
                    'foreground': colors['secondary fg'],
                    'bordercolor': colors['secondary shadow'],
                    'borderwidth': 1.0,
                    'relief': 'raised',
                    'font': 'buttons',
                    'padding': (10, 5),
                    'anchor': 'center',
            },
            'map': {
                    'background': [
                            ('disabled', colors['secondary highlight']),
                            ('!active !pressed !disabled', colors['secondary']),
                            (
                                    'active !pressed !disabled',
                                    colors['secondary shadow']
                            ),
                            ('pressed !disabled', colors['secondary shadow']),
                    ],
                    'darkcolor': [
                            ('disabled', colors['secondary highlight']),
                            ('!active !pressed !disabled', colors['secondary']),
                            (
                                    'active !pressed !disabled',
                                    colors['secondary shadow']
                            ),
                            (
                                    'pressed !disabled',
                                    colors['secondary highlight']
                            ),
                    ],
                    'lightcolor': [
                            ('disabled', colors['secondary highlight']),
                            ('!active !pressed !disabled', colors['secondary']),
                            (
                                    'active !pressed !disabled',
                                    colors['secondary shadow']
                            ),
                            (
                                    'pressed !disabled',
                                    colors['secondary highlight']
                            ),
                    ],
                    'foreground': [
                            ('disabled', colors['disabled secondary fg']),
                            ('!disabled', colors['secondary fg']),
                    ],
                    'bordercolor': [
                            ('disabled', colors['secondary highlight']),
                            ('!pressed !disabled', colors['secondary shadow']),
                            (
                                    'pressed !disabled',
                                    colors['secondary highlight']
                            ),
                    ],
                    'relief': [
                            ('disabled', 'flat'),
                            ('!pressed !disabled', 'raised'),
                            ('pressed !disabled', 'solid'),
                    ],
            },
    }
    settings['Valid.TEntry'] = {
            'configure': {
                    'fieldbackground': colors['input bg'],
                    'selectbackground': colors['select bg'],
                    'darkcolor': colors['input bg'],
                    'lightcolor': colors['input bg'],
                    'foreground': colors['input fg'],
                    'selectforeground': colors['select fg'],
                    'bordercolor': colors['border'],
                    'insertcolor': colors['primary fg'],
                    'borderwidth': 1.0,
                    'relief': 'flat',
                    'font': 'custom default',
                    'padding': (1, 0),
            },
            'map': {
                    'fieldbackground': [
                            ('disabled', colors['disabled input bg']),
                            ('!disabled', colors['input bg']),
                    ],
                    'darkcolor': [
                            ('disabled', colors['disabled input bg']),
                            ('hover !focus !disabled', colors['input bg']),
                            ('focus !disabled', colors['primary']),
                    ],
                    'lightcolor': [
                            ('disabled', colors['disabled input bg']),
                            ('hover !focus !disabled', colors['input bg']),
                            ('focus !disabled', colors['primary']),
                    ],
                    'foreground': [
                            ('disabled', colors['disabled input fg']),
                            ('!disabled', colors['input fg']),
                    ],
                    'bordercolor': [
                            ('disabled', colors['border']),
                            ('hover !focus !disabled', colors['primary']),
                            ('focus !disabled', colors['primary']),
                    ],
            },
    }
    settings['Invalid.TEntry'] = {
            'configure': {
                    'fieldbackground': colors['input bg'],
                    'selectbackground': colors['select bg'],
                    'darkcolor': colors['input bg'],
                    'lightcolor': colors['input bg'],
                    'foreground': colors['danger'],
                    'selectforeground': colors['danger'],
                    'bordercolor': colors['danger'],
                    'insertcolor': colors['primary fg'],
                    'borderwidth': 1.0,
                    'relief': 'flat',
                    'font': 'custom default',
                    'padding': (1, 0),
            },
            'map': {
                    'fieldbackground': [
                            ('disabled', colors['disabled input bg']),
                            ('!disabled', colors['input bg']),
                    ],
                    'darkcolor': [
                            ('disabled', colors['disabled input bg']),
                            ('hover !focus !disabled', colors['input bg']),
                            ('focus !disabled', colors['danger']),
                    ],
                    'lightcolor': [
                            ('disabled', colors['disabled input bg']),
                            ('hover !focus !disabled', colors['input bg']),
                            ('focus !disabled', colors['danger']),
                    ],
                    'foreground': [
                            ('disabled', colors['disabled input fg']),
                            ('!disabled', colors['danger']),
                    ],
                    'bordercolor': [
                            ('disabled', colors['border']),
                            ('!disabled', colors['danger']),
                    ],
            },
    }
    settings['ReadOnly.TCombobox'] = {
            'configure': {
                    'fieldbackground': colors['input bg'],
                    'background': colors['input bg'],
                    'selectbackground': colors['input bg'],
                    'darkcolor': colors['input bg'],
                    'lightcolor': colors['input bg'],
                    'foreground': colors['input fg'],
                    'selectforeground': colors['input fg'],
                    'bordercolor': colors['border'],
                    'insertcolor': colors['primary fg'],
                    'borderwidth': 1.0,
                    'relief': 'flat',
                    'font': 'custom default',
                    'padding': (1, 0),
            },
            'map': {
                    **settings['Valid.TEntry']['map'],
                    'arrowcolor': [
                            ('disabled', colors['disabled input fg']),
                            ('pressed', colors['primary']),
                            ('focus', colors['primary']),
                            ('hover', colors['primary'])
                    ],
            },
    }
    settings['Secondary.TNotebook'] = {
            'configure': {
                    'background': colors['primary bg'],
                    'darkcolor': colors['secondary bg'],
                    'lightcolor': colors['secondary bg'],
                    'foreground': colors['secondary bg'],
                    'bordercolor': colors['border'],
                    'borderwidth': 1.0,
                    'relief': 'flat',
                    'tabposition': 'nw',
                    'tabmargins': (0, 1, 1, 0),
            },
    }
    settings['Secondary.TNotebook.Tab'] = {
            'configure': {
                    'foreground': colors['primary fg'],
                    'bordercolor': colors['border'],
                    'borderwidth': 1.0,
                    'relief': 'flat',
                    'font': 'important',
                    'padding': (6, 5),
            },
            'map': {
                    'background': [
                            ('disabled', colors['secondary bg shadow']),
                            (
                                    '!active !selected !disabled',
                                    colors['secondary bg shadow']
                            ),
                            (
                                    'active !selected !disabled',
                                    colors['secondary bg']
                            ),
                            ('selected !disabled', colors['secondary bg']),
                    ],
                    'darkcolor': [
                            ('disabled', colors['secondary bg shadow']),
                            (
                                    '!active !selected !disabled',
                                    colors['secondary bg shadow']
                            ),
                            (
                                    'active !selected !disabled',
                                    colors['secondary bg']
                            ),
                            ('selected !disabled', colors['secondary bg']),
                    ],
                    'lightcolor': [
                            ('disabled', colors['secondary bg shadow']),
                            (
                                    '!active !selected !disabled',
                                    colors['secondary bg shadow']
                            ),
                            (
                                    'active !selected !disabled',
                                    colors['secondary bg']
                            ),
                            ('selected !disabled', colors['secondary bg']),
                    ],
                    'foreground': [
                            ('disabled', colors['disabled primary fg']),
                            ('!disabled', colors['primary fg']),
                    ],
            },
    }
    settings['Success.TProgressbar'] = {
            'configure': {
                    'background': colors['success'],
                    'darkcolor': colors['success shadow'],
                    'lightcolor': colors['success shadow'],
                    'bordercolor': colors['border'],
                    'troughcolor': colors['primary bg'],
            },
    }
    settings['Warning.TProgressbar'] = {
            'configure': {
                    'background': colors['warning'],
                    'darkcolor': colors['warning shadow'],
                    'lightcolor': colors['warning shadow'],
                    'bordercolor': colors['border'],
                    'troughcolor': colors['primary bg'],
            },
    }
    settings['Locked.TProgressbar'] = {
            'configure': {
                    'background': colors['danger'],
                    'darkcolor': colors['danger shadow'],
                    'lightcolor': colors['danger shadow'],
                    'bordercolor': colors['border'],
                    'troughcolor': colors['primary bg'],
            },
    }
    settings['Vertical.TScrollbar'] = {
            'configure': {
                    'darkcolor': colors['secondary bg'],
                    'lightcolor': colors['secondary bg'],
                    'bordercolor': colors['border'],
                    'troughcolor': colors['secondary bg'],
                    'borderwidth': 0,
                    'gripcount': 0,
            },
            'map': {
                    'background': [
                            ('disabled', colors['secondary highlight']),
                            (
                                    '!active !disabled',
                                    colors['secondary highlight']
                            ),
                            ('active !disabled', colors['secondary']),
                    ],
                    'arrowcolor': [
                            ('disabled', colors['disabled secondary fg']),
                            ('!disabled', colors['secondary fg']),
                    ],
            },
    }
    settings['Secondary.Horizontal.TSeparator'] = {
            'configure': {
                    'background': colors['border'],
            },
    }
    return settings


# End
