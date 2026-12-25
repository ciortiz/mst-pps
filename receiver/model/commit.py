"""
Model for the commit interface.
"""

from copy import deepcopy
import socket
import time

import numpy as np

from constants import ConstantsReceiver, ConstantsShared
from shared.config import TEST_MODE
from shared.utils import file_context, StateVariables


class CommitModel:
    """Model for the commit interface."""
    def __init__(self):
        self.commit_status = 'waiting'
        self.committed_state = StateVariables()
        self.candidate_state = StateVariables()
        self.confirmed = False
        self.confirmed_at = None

    def reset_generator(self):
        """Program zero demand on both channels, retaining any candidates."""
        zero = CommitModel()
        zero.write_waveform_data()
        zero.send_to_generator(configure = True)
        self.committed_state = zero.committed_state

    def _convert_to_volts(
            self,
            conversion_factor=ConstantsReceiver.KAMPS_TO_VOLTS
    ):
        """
        Map waveform values to voltages to be output by the function
        generator.

        Args
        ----
        conversion_factor (float):
            Ratio of voltage output by the function generator to current
            output by the PPS, in V/kA, resulting from hardware
            gain-related arithmetic.

        Returns
        -------
        volts_state (shared.utils.StateVariables):
            Class containing candidate waveforms, in volts.
        """
        # Use `deepcopy` to modify copy of candidates and not original object
        volts_state = deepcopy(self.candidate_state)

        volts_state.bt_wave[:, 1] *= conversion_factor
        volts_state.bp_wave[:, 1] *= conversion_factor

        return volts_state

    def _interpolate_waveforms(
            self,
            volts_state,
            time_interval=ConstantsShared.TIME_INTERVAL,
            sampling_period=ConstantsShared.SAMPLING_PERIOD
    ):
        """
        Linearly interpolate candidate voltage waveforms over the PPS
        operating window at the pulse-width-modulation switching frequency.

        Args
        ----
        volts_state (shared.utils.StateVariables):
            Class containing candidate waveforms, in volts.
        time_interval (list):
            Time interval, in ms, over which the PPS operate.
        sampling_period (float):
            Inverse of the PPS pulse-width-modulation switching frequency,
            in ms.

        Returns
        -------
        tuple:
            Interpolated BT and BP voltage signals, respectively, as
            `numpy.ndarray` types.
        """
        min_time, max_time = time_interval
        bt_time, bt_volts = volts_state.bt_wave.T
        bp_time, bp_volts = volts_state.bp_wave.T

        time_grid = np.arange(min_time, max_time, sampling_period)
        interpolated_bt = np.interp(time_grid, bt_time, bt_volts)
        interpolated_bp = np.interp(time_grid, bp_time, bp_volts)

        return interpolated_bt, interpolated_bp

    def _reformat_data(
            self,
            interpolated_bt,
            interpolated_bp,
            int_range=ConstantsReceiver.INTEGER_RANGE,
            max_voltage=ConstantsReceiver.AMPLITUDE,
            data_type=ConstantsReceiver.DATA_FORMAT
    ):
        """
        Convert interpolated voltage waveforms to the data format supported
        by the PPS function generator.

        Args
        ----
        interpolated_bt, interpolated_bp (numpy.ndarray):
            BT and BP voltage signals, respectively, interpolated over the
            PPS time grid.
        int_range (int):
            Number of non-negative integers representable by the target
            signed-integer type. For int16, say, this is 2**15 = 32768.
        max_voltage (float):
            Maximum +/- voltage amplitude programmed to the function
            generator.
        data_type (str):
            `numpy`-compatible data-type string (e.g., '<i2', 'int16')
            indicating the target format for the output.

        Returns
        -------
        reformatted (numpy.ndarray):
            2-D array of shape (2, N), with each row containing the
            converted waveform samples in the specified format.

        Notes
        -----
        Presumes that the function generator supports data represented in
            n-bit two's complement such as with the Siglent SDG1032X device
            in use at the time of writing this method in June 2025.
        """
        scaling = int_range / (max_voltage / 2.)

        scaled = np.stack([interpolated_bt, interpolated_bp]) * scaling
        rounded = np.rint(scaled)
        clipped = np.clip(rounded, -int_range, int_range - 1)
        reformatted = clipped.astype(data_type)

        return reformatted

    def write_waveform_data(
            self,
            file_bt=ConstantsReceiver.BT_FILE,
            file_bp=ConstantsReceiver.BP_FILE
    ):
        """
        Write waveform data into local files that will be sent to the
        function generator on a user commit. Prior to writing, the data are
        rescaled and reformatted as follows:
            1) Waveform values are converted from kA to V;
            2) Waveforms are interpolated over the PPS time grid; and
            3) Interpolated waveforms are converted to the data type
            supported by the PPS function generator.

        Args
        ----
        file_bt, file_bp (str):
            Path names for the local files into which BT and BP data will
            be written, respectively.

        Notes
        -----
        Presumes that the function generator supports binary data such as
            with the Siglent SDG1032X device in use at the time of writing
            this method in June 2025.
        """
        in_volts = self._convert_to_volts()
        interpolated = self._interpolate_waveforms(in_volts)
        reformatted = self._reformat_data(interpolated[0], interpolated[1])

        with file_context(file_bt, 'wb') as f_bt, \
                file_context(file_bp, 'wb') as f_bp:
            f_bt.write(reformatted[0].tobytes())
            f_bp.write(reformatted[1].tobytes())

    def _socket_send_waveforms(
            self,
            sock,
            file_bt=ConstantsReceiver.BT_FILE,
            file_bp=ConstantsReceiver.BP_FILE,
            channel_bt=ConstantsReceiver.BT_CHANNEL,
            channel_bp=ConstantsReceiver.BP_CHANNEL,
            frequency=ConstantsReceiver.FREQUENCY,
            amplitude=ConstantsReceiver.AMPLITUDE,
            offset_bt=ConstantsReceiver.BT_OFFSET,
            offset_bp=ConstantsReceiver.BP_OFFSET,
            phase=ConstantsReceiver.PHASE,
            configure = False
    ):
        """
        Transmit binary data, which encode the programmed BT and BP
        waveforms, to the PPS function generator.

        Args
        ----
        sock (socket.socket):
            Connected instrument socket.
        configure (bool):
            Restore coupling, external burst triggering and outputs when
            programming zeros on startup, reset or shutdown.
        file_bt, file_bp (str):
            Path names for the .bin-type files that contain the binary BT
            and BP data, respectively.
        channel_bt, channel_bp (int):
            Channel numbers on the function generator to which to send BT
            and BP data, respectively.
        frequency (float):
            Programmable frequency at which the function generator outputs
            the entire signal.
        amplitude (float):
            Programmable maximum voltage swing in the output of the
            function generator.
        offset_bt, offset_bp (float):
            Programmable DC offsets for the BT and BP channels,
            respectively, on the function generator.
        phase (float):
            Programmable phase offset in the output of the function
            generator.
        """
        with file_context(file_bt, 'rb') as f_bt, \
                file_context(file_bp, 'rb') as f_bp:
            data_bt = f_bt.read().decode('latin1')
            data_bp = f_bp.read().decode('latin1')

        settings = {
                'BT': (channel_bt, 'bt_wave', offset_bt, data_bt),
                'BP': (channel_bp, 'bp_wave', offset_bp, data_bp)
        }

        for channel, wavename, offset, data in settings.values():
            sync_command(
                    sock,
                    f'C{channel}:WVDT WVNM,{wavename},'
                    f'FREQ,{frequency},'
                    f'AMPL,{amplitude},'
                    f'OFST,{offset},'
                    f'PHASE,{phase},'
                    f'WAVEDATA,{data}'
            )
            sync_command(sock, f'C{channel}:ARWV NAME,{wavename}')
            if not configure:
                continue

            sync_command(sock, 'COUP TRDUCH,ON')
            sync_command(sock, f'C{channel}:BTWV STATE,ON')
            sync_command(sock, f'C{channel}:BTWV TRSR,EXT')
            sync_command(sock, f'C{channel}:OUTP ON')

    def send_to_generator(self, configure = False):
        """Send both waveforms, optionally restoring the PPS settings."""
        if not TEST_MODE:
            with socket.create_connection((
                    ConstantsReceiver.GENERATOR_IP_ADDRESS,
                    ConstantsReceiver.GENERATOR_PORT
            ), timeout = 5.) as sock:
                self._socket_send_waveforms(sock, configure = configure)
        self.committed_state = deepcopy(self.candidate_state)

    def program(self, zero):
        """
        Confirm demand only after both channels report success.

        Args
        ----
        zero (bool):
            Restore the PPS settings with zero demand if true. Otherwise
            upload the candidates using the established settings.
        """
        if not zero and not self.confirmed:
            raise RuntimeError('Reset the generator before uploading.')
        self.confirmed = False
        if zero:
            self.reset_generator()
        else:
            self.write_waveform_data()
            self.send_to_generator()
        self.confirmed_at = time.monotonic()
        self.confirmed = True


### Helper functions


def send_scpi(sock, message):
    """
    Transmit a SCPI command or query over a socket connection.

    Args
    ----
    sock (socket.socket):
        Socket object.
    message (str):
        Supported SCPI string (not ending with a line break).

    Notes
    -----
    Refer to the function generator's programming manual for a list of
        supported SCPI commands and queries to send.
    """
    msg = message + '\n'  # line break denotes the end of a command/query
    sock.sendall(msg.encode('latin1'))
    time.sleep(0.5)  # wait before sending additional messages


def esr_query(sock, command):
    """
    Query the function generator's Event Status Register (ESR) for errors
    after sending a command.

    Args
    ----
    sock (socket.socket):
        Socket object.
    command (str):
        Command previously sent to the function generator.
    """
    send_scpi(sock, '*ESR?')
    response = b''
    while not response.endswith(b'\n'):
        chunk = sock.recv(4096)
        if not chunk or len(response) + len(chunk) > 4096:
            raise ConnectionError('Incomplete or invalid ESR response.')
        response += chunk
    if response.strip() != b'0':
        raise RuntimeError(
                f'ESR {response!r} after {command.split()[0]}.'
        )


def sync_command(sock, command):
    """
    Transmit a SCPI command over a socket connection and verify
    synchronisation with the device by querying the Event Status Register.

    Args
    ----
    sock (socket.socket):
        Socket object.
    command (str):
        Supported SCPI string (not ending with a line break).
    """
    send_scpi(sock, command)
    esr_query(sock, command)


# End
