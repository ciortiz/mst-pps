"""Exercise demand retrieval without accessing an MST server."""

from datetime import date, timedelta
import unittest
from unittest.mock import Mock, patch

import numpy as np

from generator.model.archive import load_shot, shot_date, waveform
from generator.model.operations import TIMES
from shared import config


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self.mds = Mock()
        self.enterContext(patch.dict('sys.modules', MDSplus = self.mds))
        self.enterContext(patch.object(config, 'TEST_MODE', False))
        self.today = date.today()
        self.number = int(self.today.strftime('1%y%m%d001'))
        self.seconds = TIMES[:-1] / 1000
        self.amperes = np.full(1200, 1250.)

    def test_local(self):
        tree = self.mds.Tree.return_value
        signal = tree.getNode.return_value.getData.return_value
        signal.getDimensionAt.return_value.data.return_value = self.seconds
        signal.data.return_value = self.amperes
        bt, bp = load_shot(self.number)
        self.mds.Tree.assert_called_once_with('MST', self.number, 'READONLY')
        tree.close.assert_called_once()
        self.mds.Connection.assert_not_called()
        np.testing.assert_array_equal(bt, bp)
        np.testing.assert_array_equal(bt[:, 0], TIMES[:-1])
        np.testing.assert_allclose(bp[:, 1], 1.25)

    def test_single_channel(self):
        tree = self.mds.Tree.return_value
        signal = tree.getNode.return_value.getData.return_value
        signal.getDimensionAt.return_value.data.return_value = self.seconds
        signal.data.return_value = self.amperes
        for channel in ('BT', 'BP'):
            tree.getNode.reset_mock()
            wave, = load_shot(self.number, channel)
            tree.getNode.assert_called_once_with(
                    rf'\MST_CONTROL::{channel}PPS_DEMAND_INTERP'
            )
            np.testing.assert_allclose(wave[:, 1], 1.25)

    def test_remote(self):
        yesterday = self.today - timedelta(days = 1)
        number = int(yesterday.strftime('1%y%m%d021'))
        self.assertEqual(shot_date(number), yesterday)
        conn = self.mds.Connection.return_value
        signals = [self.seconds, self.amperes, self.seconds, -self.amperes]
        conn.get.side_effect = [Mock(data = Mock(return_value = values))
                for values in signals]
        with patch.object(config, 'ARCHIVE_SERVER', 'archive'):
            bt, bp = load_shot(number)
        self.mds.Connection.assert_called_once_with('archive')
        conn.closeTree.assert_called_once_with('MST', number)
        conn.disconnect.assert_called_once()
        np.testing.assert_allclose(bt[:, 1], -bp[:, 1])

    def test_rejected_records(self):
        with patch.object(config, 'TEST_MODE', True):
            with self.assertRaises(RuntimeError):
                load_shot(self.number)
        self.mds.Tree.assert_not_called()
        with self.assertRaises(ValueError):
            shot_date('1260231001')
        with self.assertRaises(ValueError):
            waveform(self.seconds[:-1], self.amperes[:-1])
        with self.assertRaises(ValueError):
            waveform(self.seconds[::-1], self.amperes)
        self.amperes[0] = np.nan
        with self.assertRaises(ValueError):
            waveform(self.seconds, self.amperes)
