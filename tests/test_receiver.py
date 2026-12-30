"""Offline regression tests for receiver transitions and waveform output."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from matplotlib.figure import Figure
import numpy as np

from constants import ConstantsReceiver
from receiver.controller.plot import PlotController
from receiver.model.commit import CommitModel, esr_query
from receiver.model.plot import PlotModel
from receiver.model.shots import ShotModel, write_shot
from shared.utils import StateVariables


class ShotTest(unittest.TestCase):
    def setUp(self):
        self.shots = ShotModel()
        self.state = StateVariables()
        self.state.bt_wave[0, 1] = 2.
        self.state.bp_wave[0, 1] = -3.

    def test_rollover(self):
        observe = self.shots.observe
        observe(('1261215048', 'IDLE', 0), self.state)
        observe(('1261215048', 'CHARGING (10 s)', 1), self.state)
        observe(('1261215048', 'DATA ACQUISITION', 11), self.state)
        self.state.bt_wave[0, 1] = 10.
        self.assertIsNone(observe(('1261216001', 'IDLE', 25), self.state))
        shot, frozen = observe(('1261216001', 'IDLE', 26), self.state)
        self.assertEqual(shot, 1261216001)
        self.assertEqual(frozen.bt_wave[0, 1], 2.)
        self.assertIsNone(observe(('1261216001', 'IDLE', 27), self.state))

    def test_abort_or_lost_broadcast(self):
        for invalid in (
                None, ('TEST', 'IDLE', 5), ('--', 'PDC', 5),
                ('1', 'IDLE', 16), ('1', 'CHARGING', 6)
        ):
            observe = ShotModel().observe
            observe((1, 'CHARGING', 0), self.state)
            observe((1, 'IDLE', 1), self.state)
            self.assertIsNone(observe(invalid, self.state))
            self.assertIsNone(observe((2, 'IDLE', 17), self.state))

    def test_listener_loss_after_confirmation(self):
        observe = self.shots.observe
        observe((1, 'CHARGING', 0), self.state)
        observe((1, 'IDLE', 1), self.state)
        self.assertIsNone(observe((2, 'IDLE', 10), self.state))
        with patch(
                'receiver.model.shots.time.monotonic', side_effect = [11, 16]
        ):
            self.assertIsNone(observe(None, None))
            shot, demand = observe(None, None)
        self.assertEqual(shot, 2)
        self.assertIsNot(demand, self.state)
        self.assertIsNone(observe((2, 'IDLE', 17), self.state))

    def test_confirmed_shot_survives_next_charge(self):
        observe = self.shots.observe
        observe((1, 'CHARGING', 0), self.state)
        observe((2, 'IDLE', 1), self.state)
        observe((2, 'CHARGING', 10), self.state)
        self.assertEqual(observe((3, 'IDLE', 16), self.state)[0], 2)
        self.assertEqual(observe((3, 'IDLE', 31), self.state)[0], 3)

    def test_unconfirmed_or_no_charge(self):
        self.shots.observe((1, 'IDLE', 0), self.state)
        self.assertIsNone(self.shots.observe((2, 'IDLE', 16), self.state))
        self.shots.observe((2, 'CHARGING', 17), self.state)
        with self.assertLogs(level = 'WARNING'):
            self.shots.observe((3, 'IDLE', 18), None)
        self.assertIsNone(self.shots.observe((3, 'IDLE', 34), self.state))

    def test_archive_error_identifies_node(self):
        mds = Mock()
        node = mds.Tree.return_value.getNode.return_value
        node.putData.side_effect = PermissionError('Access denied')
        with patch.dict('sys.modules', MDSplus = mds):
            with patch('receiver.model.shots.TEST_MODE', False):
                with self.assertRaisesRegex(
                        RuntimeError, 'BTPPS_DEMAND_INTERP.*PermissionError'
                ):
                    write_shot(42, self.state)
        mds.Tree.return_value.close.assert_called_once()

    def test_archive(self):
        mds = Mock()
        tree = mds.Tree.return_value
        nodes = [Mock(), Mock()]
        tree.getNode.side_effect = nodes
        mds.Float64Array.side_effect = lambda data: Mock(values = data)
        mds.Signal.side_effect = lambda y, raw, x: (y, x)
        with patch.dict('sys.modules', MDSplus = mds):
            with patch('receiver.model.shots.TEST_MODE', True):
                write_shot(42, self.state)
                mds.Tree.assert_not_called()
            with patch('receiver.model.shots.TEST_MODE', False):
                write_shot(42, self.state)
        mds.Tree.assert_called_once_with('MST', 42, 'NORMAL')
        tree.close.assert_called_once()
        self.assertEqual(
                [call.args[0] for call in tree.getNode.call_args_list],
                [ConstantsReceiver.BT_NODE, ConstantsReceiver.BP_NODE]
        )
        for node, peak in zip(nodes, (2000., -3000.)):
            current, times = node.putData.call_args.args[0]
            current.setUnits.assert_called_once_with('A')
            times.setUnits.assert_called_once_with('s')
            self.assertEqual(len(times.values), 1200)
            np.testing.assert_allclose(times.values[[0, -1]], [-.014, .1059])
            np.testing.assert_allclose(
                    current.values[[0, 600]], [peak, peak / 2]
            )


class ReceiverTest(unittest.TestCase):
    def test_rescale(self):
        axes = Figure().add_subplot()
        axes.set_xlim(-14, 106)
        view = SimpleNamespace(
                axes = axes, twin_axes = axes.twinx(),
                reference = axes.axvline(0), mpl_canvas = Mock()
        )
        controller = PlotController(view, PlotModel())
        state = StateVariables()
        for peak in (20., .05, 10.):
            state.bt_wave[0, 1] = peak
            state.bp_wave[0, 1] = -peak
            controller.update_plot(state, state)
            self.assertAlmostEqual(axes.get_ylim()[1], 1.05 * peak)
            self.assertAlmostEqual(view.twin_axes.get_ylim()[0], -1.05 * peak)
            self.assertEqual(axes.get_xlim(), (-14, 106))
            self.assertIn(view.reference, axes.lines)

    def test_routine_upload_requires_setup(self):
        model = CommitModel()
        with patch.object(model, 'write_waveform_data') as write:
            with self.assertRaises(RuntimeError):
                model.program(False)
            write.assert_not_called()

    def test_failed_programming(self):
        model = CommitModel()
        model.confirmed = True
        with patch.object(model, 'write_waveform_data', side_effect = OSError):
            with self.assertRaises(OSError):
                model.program(False)
        self.assertFalse(model.confirmed)

    @patch('receiver.model.commit.send_scpi')
    def test_instrument_error(self, send):
        sock = Mock()
        for response in (b'32\n', b''):
            sock.recv.return_value = response
            with self.assertRaises((RuntimeError, ConnectionError)):
                esr_query(sock, 'C1:OUTP ON')

    def test_serialised_zero_demand(self):
        """Exercise the live command path with a simulated instrument."""

        from pathlib import Path
        from tempfile import TemporaryDirectory

        model = CommitModel()
        model.candidate_state.bt_wave[0, 1] = 12.
        sock = Mock()
        sock.recv.return_value = b'0\n'
        send = CommitModel._socket_send_waveforms
        write = CommitModel.write_waveform_data

        def upload(model, sock, configure):
            send(model, sock, *files, configure = configure)

        module = 'receiver.model.commit'
        with TemporaryDirectory() as directory:
            files = (Path(directory) / 'bt.bin', Path(directory) / 'bp.bin')
            with (
                    patch('receiver.model.commit.TEST_MODE', False),
                    patch('receiver.model.commit.time.sleep'),
                    patch(f'{module}.socket.create_connection') as connect,
                    patch.object(
                            CommitModel, 'write_waveform_data',
                            lambda m: write(m, *files)
                    ),
                    patch.object(CommitModel, '_socket_send_waveforms', upload)
            ):
                connect.return_value.__enter__.return_value = sock
                model.program(True)
                self.assertTrue(model.confirmed)
                calls = sock.sendall.call_args_list
                commands = [call.args[0] for call in calls]
                waves = [cmd for cmd in commands if b':WVDT ' in cmd]
                self.assertEqual(len(waves), 2)
                for channel, command in enumerate(waves, 1):
                    self.assertTrue(command.startswith(f'C{channel}:'.encode()))
                    zeros = b'WAVEDATA,' + bytes(2400) + b'\n'
                    self.assertTrue(command.endswith(zeros))
                self.assertEqual(model.candidate_state.bt_wave[0, 1], 12.)
                self.assertIn(b'C1:BTWV TRSR,EXT\n', commands)
                self.assertIn(b'C2:OUTP ON\n', commands)
                sock.sendall.reset_mock()
                model.program(False)
                routine = [
                        call.args[0].split()[0]
                        for call in sock.sendall.call_args_list
                ]
                self.assertEqual(routine, [
                        b'C1:WVDT', b'*ESR?', b'C1:ARWV', b'*ESR?',
                        b'C2:WVDT', b'*ESR?', b'C2:ARWV', b'*ESR?'
                ])
                model.candidate_state.bt_wave[0, 1] = 8.
                sock.recv.return_value = b'1\n'
                with self.assertRaises(RuntimeError):
                    model.program(False)
                self.assertFalse(model.confirmed)
                self.assertEqual(model.committed_state.bt_wave[0, 1], 12.)
