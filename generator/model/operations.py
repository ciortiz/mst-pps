"""Operate on primary-current waveforms on the PPS sampling grid."""

import numpy as np

from constants import ConstantsGenerator as PPS


TICKS = round(1 / PPS.SAMPLING_PERIOD)  # samples / ms
NYQUIST = 500 * TICKS  # Hz
FIRST, LAST = PPS.TIME_INTERVAL
# Include the final anchor for the editor. The receiver samples up to it.
TIMES = np.arange(round(FIRST * TICKS), round(LAST * TICKS) + 1) / TICKS


def check_time(time):
    """Require an exact PPS sample time in ms."""
    if not FIRST <= time <= LAST or time != round(time, PPS.TIME_DECIMALS):
        raise ValueError(
                f'Use {PPS.SAMPLING_PERIOD} ms steps from {FIRST} to {LAST} ms.'
        )


def replace_interval(wave, field, times, current):
    """Replace consecutive PPS samples and preserve the surrounding ramps."""
    low, high = PPS.BT_LIMITS if field == 'BT' else PPS.BP_LIMITS
    if not np.all((low <= current) & (current <= high)):
        raise ValueError(f'Keep {field} demand within {low} to {high} kA.')
    edited = np.column_stack((times, np.round(current, PPS.CURRENT_DECIMALS)))
    # Anchor both edges so a change cannot extend into a distant ramp.
    start, stop = times[0], times[-1]
    outside = wave[(wave[:, 0] < start) | (wave[:, 0] > stop)]
    guards = []
    for time in (start - PPS.SAMPLING_PERIOD, stop + PPS.SAMPLING_PERIOD):
        time = round(time, PPS.TIME_DECIMALS)
        if FIRST <= time <= LAST and time not in outside[:, 0]:
            guards.append([time, np.interp(time, *wave.T)])
    result = np.vstack((outside, edited, np.reshape(guards, (-1, 2))))
    return result[result[:, 0].argsort()]


def arithmetic(wave, operation, field, value, start, stop):
    """
    Edit one channel over an inclusive interval without changing the input.

    Args
    ----
    wave (numpy.ndarray):
        Ordered time (ms) and primary current (kA) pairs.
    operation, field (str):
        Arithmetic operation and the channel whose limits apply.
    value (float):
        Primary kA for offsets or a dimensionless scale factor.
    start, stop (float):
        First and last sample times in ms.
    """
    check_time(start)
    check_time(stop)
    start, stop = sorted((start, stop))
    if not np.isfinite(value):
        raise ValueError('Enter a finite value.')
    if operation == 'Divide' and value == 0:
        raise ValueError('Cannot divide by zero.')
    functions = {
            'Add': np.add, 'Subtract': np.subtract,
            'Multiply': np.multiply, 'Divide': np.divide
    }
    selected = TIMES[(TIMES >= start) & (TIMES <= stop)]
    current = np.interp(selected, *wave.T)
    with np.errstate(over = 'ignore'):
        current = functions[operation](current, value)
    return replace_interval(wave, field, selected, current)


def defaults(mode):
    """Return independent oscillation settings for each template."""
    settings = {}
    for field in ('BT', 'BP'):
        amplitude = .9 if mode == 'RFP' else 0.1
        if field == 'BP':
            amplitude = 20. if mode == 'RFP' else 10.
        settings[field] = dict(
                shape = 'Sine', start = 15., initial = amplitude,
                final = amplitude, low = 100., high = 100.,
                phase = 0., delay = 0.
        )
    return settings


def oscillation_start(field, settings, stop):
    """Check the effective onset in ms, including any triangle delay."""
    start = settings['start']
    if settings['shape'] == 'Triangle':
        delay = settings['delay']
        if not 0 <= delay <= LAST - FIRST:
            raise ValueError('Use a nonnegative delay within the PPS window.')
        if delay != round(delay, PPS.TIME_DECIMALS):
            raise ValueError('Use 0.1 ms steps for the delay.')
        start = round(start + delay, PPS.TIME_DECIMALS)
    if start >= stop:
        raise ValueError(
                f'Start {field} oscillations before ramp-down ({stop} ms).'
        )
    return start


def superimpose(wave, field, settings, scale, stop, percent = False):
    """
    Add a linear amplitude and frequency sweep to the sampled background.

    Args
    ----
    wave (numpy.ndarray):
        Ordered time (ms) and primary current (kA) pairs.
    field (str):
        BT or BP.
    settings (dict):
        Start and delay in ms, amplitudes, frequencies in Hz, shape and
        sine phase in multiples of pi.
    scale (float):
        Signed primary kA per unit of the specified amplitude.
    stop (float):
        First time in ms with no oscillatory contribution.
    percent (bool):
        Express BT amplitude limits as percentages on the Tokamak tab.
    """
    start = settings['start']
    check_time(start)
    check_time(stop)
    f0, f1 = settings['low'], settings['high']
    if not (0 <= f0 <= NYQUIST and 0 <= f1 <= NYQUIST):
        raise ValueError(f'Use frequencies from 0 to {NYQUIST} Hz.')
    a0, a1 = settings['initial'], settings['final']
    if not (0 <= a0 < np.inf and 0 <= a1 < np.inf):
        raise ValueError('Use finite, nonnegative amplitudes.')
    start = oscillation_start(field, settings, stop)

    selected = TIMES[(TIMES >= start) & (TIMES < stop)]
    elapsed = selected - start
    fraction = elapsed / (stop - start)
    # Integral of the instantaneous frequency, in cycles.
    cycles = elapsed * (f0 + (f1 - f0) * fraction / 2) / 1000
    if settings['shape'] == 'Triangle':
        signal = 1 - 4 * np.abs((cycles + 0.25) % 1 - 0.5)
    else:
        phase = settings['phase']
        if not -2 <= phase <= 2:
            raise ValueError('Keep phase within [-2, 2] x pi.')
        signal = np.sin(np.pi * (2 * cycles + phase % 2))

    current = np.interp(selected, *wave.T)
    with np.errstate(over = 'ignore', invalid = 'ignore'):
        offset = (scale * signal) * (a0 + (a1 - a0) * fraction)
    low, high = PPS.BT_LIMITS if field == 'BT' else PPS.BP_LIMITS
    if not np.all((low <= current + offset) & (current + offset <= high)):
        # Find a common upper bound on both endpoints. The linear envelope
        # cannot exceed its larger endpoint at any intermediate sample.
        unit = scale * signal
        room = np.where(unit > 0, high - current, current - low)
        moving = unit != 0
        limit = np.min(room[moving] / np.abs(unit[moving]))
        suffix = ' plasma kA' if field == 'BP' else ' x F'
        if percent:
            limit *= 100
            suffix = '% of flat-top'
        digits = 10 ** PPS.CURRENT_DECIMALS
        limit = np.floor(limit * digits) / digits
        raise ValueError(
                f'Keep combined {field} within [{low}, {high}] kA. '
                f'Both amplitudes at or below {limit}{suffix} will fit.'
        )
    current += offset
    return replace_interval(wave, field, selected, current)


class OscillationErrors(ValueError):
    """Collect failures for both independently sampled channels."""
    def __init__(self, errors):
        self.errors = errors
        super().__init__('\n'.join(errors.values()))


def oscillate(model, waves, settings):
    """Apply the template's signed amplitude conventions to both channels."""
    values = model.values
    if 'var_flattop_end' in values:
        stop = values['var_flattop_end']
        bt_scale = model.F_to_ITpri()
    else:
        stop = values['var_BP_flattop_end']
        bt_scale = model.BTW_to_ITpri()
    bp_scale = np.sign(values['var_plasma_current']) / PPS.IPPRI_TO_IP
    results = []
    errors = {}
    for field, wave, scale in zip(('BT', 'BP'), waves, (bt_scale, bp_scale)):
        try:
            results.append(superimpose(
                    wave, field, settings[field], scale, stop,
                    percent = field == 'BT' and 'var_BP_flattop_end' in values
            ))
        except ValueError as error:
            errors[field] = str(error)
    if errors:
        raise OscillationErrors(errors)
    return tuple(results)


# End
