"""Regression tests for candidate generation and publication."""

from io import StringIO
import unittest
from unittest.mock import patch

import numpy as np

from constants import ConstantsGenerator
from generator.model.files import load_waveforms, save_waveforms
from generator.model.main import Model
from generator.model.templates import TemplateModel
from generator.model.validators import full_limits_validator, order_validator
from shared.utils import StateVariables


class WaveformTest(unittest.TestCase):
    def setUp(self):
        with patch('generator.model.main.Path.mkdir'):
            self.model = Model(None)

    def test_text(self):
        wave = np.array([[-14., 0.], [0., 1.23456], [106., 0.]])
        text = self.model.array_to_str(wave)
        np.testing.assert_array_equal(self.model.str_to_array(text), wave)
        self.assertFalse(self.model.str_to_array('1,2,3'))
        self.assertFalse(self.model.str_to_array('1,invalid'))

    def test_limits_and_order(self):
        wave = np.array([[-14., -26.4], [106., 26.4]])
        self.assertTrue(full_limits_validator(wave, wave, ConstantsGenerator))
        self.assertFalse(order_validator(wave[::-1]))
        self.assertFalse(order_validator(np.repeat(wave, 2, axis = 0)))
        wave[1, 1] += 0.00001
        self.assertFalse(full_limits_validator(wave, wave, ConstantsGenerator))

    def test_padding(self):
        for field in ('bt_wave', 'bp_wave'):
            state = StateVariables()
            longer = np.array([[-14., 0.], [1., 1.23456], [106., 0.]])
            setattr(state, field, longer)
            file = StringIO()
            save_waveforms(file, state)
            file.seek(0)
            bt, bp = load_waveforms(file)
            np.testing.assert_array_equal(bt, state.bt_wave)
            np.testing.assert_array_equal(bp, state.bp_wave)

    def test_failed_commit(self):
        committed = self.model.commit_state
        previous = self.model.revert_state
        with patch('generator.model.main.save_common', side_effect = OSError):
            with self.assertRaises(OSError):
                self.model.commit_candidates()
        self.assertIs(committed, self.model.commit_state)
        self.assertIs(previous, self.model.revert_state)

    def test_reversal(self):
        self.assertEqual(TemplateModel.reversal_time(0., 0.), 1.5)
        self.assertEqual(TemplateModel.reversal_time(200., 280.), 6.5)

    def test_rfp_fixed_times(self):
        model = TemplateModel({
                'var_plasma_current': 200., 'var_toroidal_field': 280.,
                'var_reversal_parameter': -.15, 'var_reversal_time': 6.5,
                'var_BT_flattop_start': 8., 'var_flattop_end': 40.,
                'var_waveform_end': 50., 'var_bias_amplitude': 1.,
                'checkbutton_F_ramp': False
        })
        bt, bp = model.RFP_arrays()
        np.testing.assert_array_equal(bt[:4, 0], [-14., -3., -1.3, 1.])
        np.testing.assert_array_equal(
                bp[:, 0], [-14., -13.9, .5, .6, 40., 50., 106.]
        )

    def tokamak(self, end, stop):
        return TemplateModel({
                'var_plasma_current': 50., 'var_toroidal_field': 1300.,
                'var_BP_flattop_end': 40., 'var_BP_waveform_end': end,
                'var_bias_amplitude': 0., 'var_corecock_amplitude': 24.,
                'var_corecock_end': stop
        }).tokamak_arrays()

    def test_tokamak_linked_timing(self):
        for end, stop in ((45., 100.), (52.3, 98.7), (96.9, 102.)):
            bt, bp = self.tokamak(end, stop)
            np.testing.assert_array_equal(
                    bp[:, 0], [-14., -13.9, .5, .6, 40., end, 106.]
            )
            self.assertEqual(bp[5, 1], 0.)
            np.testing.assert_array_equal(bt[:4, 0], [-14., -7., -1., end])
            self.assertEqual(bt[2, 1], bt[3, 1])
            np.testing.assert_allclose(bt[4:7, 0], [end + 5., stop, stop + 4.])
            np.testing.assert_array_equal(bt[4:7, 1], [-24., -24., 0.])
            self.assertTrue(order_validator(bt))
            self.assertEqual(bt[-1, 0], 106.)

    def test_tokamak_conflicts(self):
        for end, stop in ((95., 100.), (96., 100.), (45., 102.1)):
            with self.assertRaises(ValueError):
                self.tokamak(end, stop)
