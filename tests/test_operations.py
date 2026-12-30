"""Numerical checks on the editor grid, including both ramp boundaries."""

import unittest

import numpy as np

from generator.model.operations import (
        arithmetic, defaults, oscillate, superimpose, TIMES
)
from generator.model.templates import TemplateModel


class OperationTest(unittest.TestCase):
    def setUp(self):
        self.wave = np.array([[-14., -1.4], [106., 10.6]])
        self.settings = defaults('RFP')['BT']
        self.settings.update(initial = 1., final = 1.)
        self.settings.update(start = 0., low = 2500., high = 2500.)
        self.background = TIMES / 10

    def signal(self, **kwargs):
        settings = dict(self.settings, **kwargs)
        wave = superimpose(self.wave, 'BT', settings, 1., 1.)
        self.assertTrue(np.all(np.diff(wave[:, 0]) > 0))
        self.assertLessEqual(len(wave), 14)
        np.testing.assert_array_equal(wave[[0, -1]], self.wave)
        delta = np.interp(TIMES, *wave.T) - self.background
        np.testing.assert_allclose(delta[TIMES < 0], 0., atol = 1e-10)
        np.testing.assert_allclose(delta[TIMES >= 1], 0., atol = 1e-10)
        return delta[(TIMES >= 0) & (TIMES < 1)]

    def test_defaults(self):
        for mode in ('RFP', 'Tokamak'):
            for field, profile in defaults(mode).items():
                self.assertEqual((profile['low'], profile['high']), (100, 100))
                if mode == 'RFP':
                    amplitude = .9 if field == 'BT' else 20.
                    self.assertEqual(profile['initial'], amplitude)
                    self.assertEqual(profile['final'], amplitude)

    def test_phase(self):
        self.assertEqual(len(TIMES), 1201)
        np.testing.assert_allclose(
                self.signal(phase = .5)[:5], [1, 0, -1, 0, 1], atol = 1e-10
        )
        np.testing.assert_allclose(
                self.signal(low = 5000., high = 5000., phase = .5),
                [1, -1] * 5
        )

    def test_F_range(self):
        for ip in (-528., 200., 350.):
            low, high = TemplateModel.F_limits(ip, 280.)
            for F, allowed in (
                    (low, True), (high, True), (low - .01, False),
                    (high + .001, False)
            ):
                model = TemplateModel(dict(
                        var_plasma_current = ip, var_toroidal_field = 280.,
                        var_reversal_parameter = F
                ))
                self.assertEqual(abs(model.F_to_ITpri()) <= 26.4, allowed)

    def test_sweep(self):
        actual = self.signal(low = 0., high = 4000., initial = 0., final = 2.)
        t = np.arange(10) / 10
        expected = 2 * t * np.sin(4 * np.pi * t ** 2)
        np.testing.assert_allclose(actual, expected, atol = .000005)

    def test_nyquist(self):
        zero = self.signal(low = 5000., high = 5000.)
        np.testing.assert_allclose(zero, 0., atol = 1e-10)
        with self.assertRaisesRegex(ValueError, 'phase'):
            self.signal(phase = 2.01)

    def test_triangle(self):
        np.testing.assert_allclose(
                self.signal(shape = 'Triangle', delay = .2),
                [0, 0, 0, 1, 0, -1, 0, 1, 0, -1], atol = 1e-10
        )

    def test_limits(self):
        for invalid in (
                dict(low = -1), dict(high = 5001), dict(start = .05),
                dict(initial = -1), dict(initial = 100, phase = .5),
                dict(start = 1.), dict(shape = 'Triangle', delay = 1.),
                dict(low = np.nan), dict(final = np.inf)
        ):
            with self.subTest(invalid), self.assertRaises(ValueError):
                self.signal(**invalid)

    def test_signed_scales(self):
        for mode in ('RFP', 'Tokamak'):
            values = dict(var_plasma_current = -50., var_toroidal_field = 280.)
            settings = defaults(mode)
            for profile in settings.values():
                profile.update(phase = .5, start = 0.)
            if mode == 'RFP':
                values.update(
                        var_flattop_end = 1., var_reversal_parameter = -.2
                )
            else:
                values.update(var_BP_flattop_end = 1., var_BP_waveform_end = 5.)
            model = TemplateModel(values)
            bt, bp = oscillate(model, (self.wave, self.wave), settings)
            self.assertLess(dict(bp)[0.], 0)
            self.assertEqual(np.sign(dict(bt)[0.]), -1 if mode == 'RFP' else 1)
            for wave in (bt, bp):
                np.testing.assert_allclose(
                        np.interp(TIMES[150:], *wave.T), self.background[150:]
                )

    def test_arithmetic(self):
        for operation, expected in (
                ('Add', 3.), ('Subtract', -1.), ('Multiply', 2.), ('Divide', .5)
        ):
            wave = arithmetic(self.wave, operation, 'BP', 2., 10., 11.)
            np.testing.assert_array_equal(
                    wave, arithmetic(self.wave, operation, 'BP', 2., 11., 10.)
            )
            samples = dict(wave)
            self.assertEqual(samples[10.], expected)
            self.assertAlmostEqual(samples[9.9], .99)
            self.assertNotEqual(samples[11.], 1.1)
            self.assertAlmostEqual(samples[11.1], 1.11)
            np.testing.assert_array_equal(wave[[0, -1]], self.wave)
        for operation, value, start, stop in (
                ('Divide', 0, 0, 1), ('Add', 100, 0, 1),
                ('Subtract', 1, -15, 1)
        ):
            with self.assertRaises(ValueError):
                arithmetic(self.wave, operation, 'BT', value, start, stop)


# End
