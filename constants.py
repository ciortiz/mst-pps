"""Global constants for the applications that program the PPS."""

import numpy as np

from shared import config


MU_0 = 12.5663706127  # G m / kA


def IT_to_BTW():
    """
    Compute the conversion factor between secondary toroidal current to
    edge toroidal field using Ampere's law.

    The relation between edge toroidal field and secondary toroidal current
    is given by Ampere's law,
        BT(a) = mu_0 * IT / (2 * pi * r_loop),
    where r_loop is the Amperian loop radius and mu_0 denotes the magnetic
    permeability. However, because MST's aspect ratio is finite, this
    relation only holds approximately, and so a correction is made to the
    loop radius to reduce error.

    Returns
    -------
    IT_to_BTW (float):
        Conversion factor.
    """
    magnetic_permeability = MU_0
    major_radius = 1.5  # m
    loop_radius = 0.97 * major_radius  # correction to cylindrical approx.

    IT_to_BTW = magnetic_permeability / (2 * np.pi * loop_radius)

    return IT_to_BTW


class ConstantsShared:
    """Constants shared between both applications."""
    # ... filepaths
    COMMON_FILE = str(config.DATA / 'common.csv')

    # ... logic
    TIME_DECIMALS = 1  # constrained by sampling-period precision
    TIME_INTERVAL = [-14., 106.]  # ms, PPS operating window
    SAMPLING_PERIOD = 0.1  # ms, inverse of the PPS PWM frequency

    # ... miscellaneous
    PLC_MULTICAST = config.PLC_MULTICAST

    # ... cosmetics
    FIGURE_SIZE = (5, 4)
    BT_PLOT_LABEL = r'$B_t$ Primary (kA)'
    BP_PLOT_LABEL = r'$B_p$ Primary (kA)'
    BT_PLOT_COLOR = '#1E56A0'
    BP_PLOT_COLOR = '#D10801'
    COLORS = {  # for a light, generally gray-white theme
            'success': '#02B875',
            'success highlight': '#61D3A9',
            'success shadow': '#017349',
            'success disabled': '#70877E',
            'primary': '#2780E3',
            'primary highlight': '#81B5EE',
            'primary shadow': '#1867BE',
            'secondary': '#7E8081',
            'secondary highlight': '#B1B2B3',
            'secondary shadow': '#646667',
            'warning': '#FFFF00',
            'warning shadow': '#9F9F00',
            'danger': '#E34234',
            'danger shadow': '#8E2921',
            'danger disabled': '#8C7876',
            'dark': '#3C415E',
            'dynamic info': '#2100F1',
            'static info': '#A64982',
            'primary bg': '#E8EAEC',
            'primary fg': '#000000',
            'disabled primary fg': '#191919',
            'secondary bg': '#FFFFFF',
            'secondary bg shadow': '#F2F2F2',
            'secondary fg': '#FFFFFF',
            'disabled secondary fg': '#CCCCCC',
            'input bg': '#FFFFFF',
            'disabled input bg': '#E5E5E5',
            'input fg': '#000000',
            'disabled input fg': '#191919',
            'select bg': '#B2B2B2',
            'select fg': '#FFFFFF',
            'border': '#CED4DA'
    }
    MPL_PARAMS = {  # custom global `matplotlib` parameters
            'font.family': 'sans-serif',
            'pdf.fonttype': 42,
            'font.size': 12,
            'lines.linewidth': 2,
            'axes.labelsize': 13,
            'xtick.direction': 'in',
            'xtick.top': True,
            'xtick.minor.visible': False,
            'ytick.direction': 'in',
            'ytick.right': True,
            'ytick.minor.visible': False,
            'axes.titlesize': 13,
            'text.color': '#000000',
            'axes.labelcolor': '#000000',
            'xtick.color': '#000000',
            'axes.edgecolor': '#000000',
            'figure.facecolor': '#FFFFFF',
            'axes.facecolor': '#FFFFFF'
    }


class ConstantsGenerator(ConstantsShared):
    """Constants specific to the signal generator."""
    TREE_NAME = 'MST'
    MAGNETISING_NODE = r'\mraw_ops::mag_cur_rogow_r'
    MAGNETISING_SCALE = -6.0  # primary kA per raw unit

    # ... filepaths
    SAVE_DIR = str(config.DATA / 'generator_files/saved') + '/'
    RFP_PREV_DIR = str(config.DATA / 'generator_files/previous/rfp') + '/'
    TOKAMAK_PREV_DIR = str(config.DATA / 'generator_files/previous/tokamak/')

    # ... logic
    MAX_MODULE_CURRENT = 2.2  # kA, administrative limit (true max is 2.4 kA)
    BT_TRIPLETS = 12  # qty of triplets on BT
    BP_TRIPLETS = 12  # qty of triplets on BP
    BT_MAX_PRIMARY = np.round(BT_TRIPLETS * MAX_MODULE_CURRENT, 1)
    BP_MAX_PRIMARY = np.round(BP_TRIPLETS * MAX_MODULE_CURRENT, 1)
    BT_LIMITS = [-BT_MAX_PRIMARY, BT_MAX_PRIMARY]
    BP_LIMITS = [-BP_MAX_PRIMARY, BP_MAX_PRIMARY]
    BT_TURNS_RATIO = 40
    BP_TURNS_RATIO = 20
    CURRENT_DECIMALS = 5
    ITPRI_TO_BTW = IT_to_BTW() * BT_TURNS_RATIO  # G / kA
    IPPRI_TO_IP = float(BP_TURNS_RATIO)
    FIGURE_SIZE = (5, 4.5)


class ConstantsReceiver:
    """Constants specific to the signal receiver."""
    # ... filepaths
    BT_FILE = str(config.DATA / 'receiver_files/to_BT_channel.bin')
    BP_FILE = str(config.DATA / 'receiver_files/to_BP_channel.bin')

    # ... logic
    LOCKOUT_TIME = 15  # s, prevent user commits below this charge-state t-minus

    # ... MDSplus
    TREE_NAME = 'MST'
    BT_NODE = r'\MST_CONTROL::BTPPS_DEMAND_INTERP'
    BP_NODE = r'\MST_CONTROL::BPPPS_DEMAND_INTERP'
    SHOT_DELAY = 15.  # s after leaving the charging state

    # ... function generator
    KAMPS_TO_VOLTS = 5. / 60.  # V / kA, derived from hardware gain arithmetic
    INTEGER_RANGE = 2**15  # output resolution (signed 16-bit integers)
    DATA_FORMAT = '<i2'  # `numpy` little-endian 16-bit signed-integer type
    FREQUENCY = 1e3 / np.diff(ConstantsShared.TIME_INTERVAL)[0]  # Hz
    AMPLITUDE = 10.  # V, pk-pk amplitude
    BT_OFFSET = 0.0152  # V DC, apply to zero primary output on 0-kA demand
    BP_OFFSET = 0.0186  # V DC, apply to zero primary output on 0-kA demand
    PHASE = 0.  # degrees
    GENERATOR_IP_ADDRESS = config.GENERATOR_IP_ADDRESS
    GENERATOR_PORT = config.GENERATOR_PORT
    BT_CHANNEL = 1
    BP_CHANNEL = 2


# End
