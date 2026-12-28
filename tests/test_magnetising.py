"""Check calibration, clipping and timing without a live tree."""

import sys
import unittest
from unittest.mock import Mock, patch

import numpy as np

from constants import ConstantsGenerator as PPS
from generator.model.magnetising import adjust_bp, read_current


class MagnetisingTest(unittest.TestCase):
    def test_local_read(self):
        mds = Mock()
        tree = mds.Tree.return_value
        signal = tree.getNode.return_value.getData.return_value
        signal.data.return_value = [.25, -.5]
        signal.getDimensionAt.return_value.data.return_value = [.001, .002]
        with patch.dict(sys.modules, MDSplus = mds), patch(
                'generator.model.magnetising.TEST_MODE', False):
            times, values = read_current(123)
        mds.Tree.assert_called_once_with('MST', 123, 'READONLY')
        tree.getNode.assert_called_once_with(r'\mraw_ops::mag_cur_rogow_r')
        tree.close.assert_called_once()
        np.testing.assert_array_equal(times, [1., 2.])
        np.testing.assert_array_equal(values, [-1.5, 3.])

    def test_flat_top(self):
        wave = np.array([[-14., -1.], [1., 2.], [1.1, 0.], [106., 2.]])
        times = np.array([1., 1.2])
        result, clipped = adjust_bp(wave, (1., 1.2), times, np.array([40, -60]))
        self.assertTrue(clipped)
        low, high = PPS.BP_LIMITS
        np.testing.assert_allclose(
                np.interp([1., 1.1, 1.2], *result.T), [high, 0., low]
        )
        outside = [-14., .9, 1.3, 105.]
        np.testing.assert_allclose(
                np.interp(outside, *result.T), np.interp(outside, *wave.T)
        )
        for bad in ([1., 1.1], [1., 1.], [1., np.nan]):
            with self.assertRaises(ValueError):
                adjust_bp(wave, (1., 1.2), np.array(bad), np.ones(2))
