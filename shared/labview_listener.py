"""
Data from the programmable logic controller (PLC) is transmitted via the
operator-LabVIEW multi-cast. A local broadcast of these data is conducted
on Eos. The listener to this local broadcast is defined herein.
"""

import logging
import threading
import time

import zmq

from constants import ConstantsShared
from .config import TEST_MODE
from .utils import RunOnce


class LabVIEWSubscriber:
    """Interceptor of transmitted PLC data."""
    def __init__(self):
        self.shot_number = '--'
        self.state = '--'
        self.last_broadcast = None
        self.fault_counter = 0  # tracks no. of soft failed interceptions
        self.is_alive = True  # flag recording subscriber lifetime
        self.message_received = TEST_MODE  # wait for the first live message

        self.broadcast_missing = False
        self.context = zmq.Context()
        self.subscriber = None

    def connect(self, address = ConstantsShared.PLC_MULTICAST):
        """
        Initialise ZeroMQ processes.

        Args
        ----
        address (str):
            Endpoint specifying how the subscriber connects with the
            publisher.
        """
        try:
            self.subscriber = self.context.socket(zmq.SUB)
            self.subscriber.connect(address)
            self.subscriber.setsockopt_string(zmq.SUBSCRIBE, '')
            self.subscriber.setsockopt(zmq.LINGER, 0)
        except zmq.ZMQError as e:
            logging.critical(f'Failed to form socket connection: {e}')
            raise

    def process_broadcast(self, broadcast):
        """
        Re-format the intercepted broadcast and save to appropriate
        attributes.

        Args
        ----
        broadcast (str):
            Message intercepted from the broadcast.
        """
        split_broadcast = broadcast.split(',')
        relevant_str = split_broadcast[-1].rsplit('-', 1)
        status_str = relevant_str[0].upper()

        if status_str == 'PDC':
            new_shot_number = '--'
            new_state = status_str
        else:
            new_shot_number = relevant_str[1]

            if ':' in status_str:
                # Countdown state
                state_str, t_minus_str = status_str.split(':')
                state_str = (  # shorten 'CHARGING' string
                        state_str[:8] if
                        state_str.startswith('CHARGING') else state_str
                )
                t_minus_str = t_minus_str.split()[0][1:]
                new_state = f'{state_str} ({t_minus_str} s)'
            else:
                # 'IDLE'
                new_state = status_str

        self.shot_number = new_shot_number
        self.state = new_state
        # Publish both fields together for consumers matching shots to states.
        self.last_broadcast = (new_shot_number, new_state, time.monotonic())

    @RunOnce
    def notify_no_message(self):
        """Inform the user that no message was pulled."""
        logging.error(
                'Lost the PLC-data multicast. Locking the interface'
                ' until the multicast is recovered.'
        )

    def listen_loop(self):
        """
        Listen in on and process the broadcast.

        Notes
        -----
        The listener fails frequently to pick up a broadcast (`zmq.Again`
            exception). To avoid providing to the user false faults, set
            a fault counter that sums only with repeated faults and gets
            reset any time a broadcast is successfully intercepted.
        """
        try:
            broadcast = self.subscriber.recv_string(flags = zmq.NOBLOCK)
            self.fault_counter = 0

            if broadcast:
                self.process_broadcast(broadcast)
            else:
                logging.critical(
                        'The intercepted broadcast message is empty. No'
                        ' meaningful data can be retrieved.'
                )
                self.close()
                raise RuntimeError

            LabVIEWSubscriber.notify_no_message.reset(self)
            self.message_received = True
            self.broadcast_missing = False

        except zmq.Again:
            self.fault_counter += 1
            if self.fault_counter == 3:
                # 3 faults in a row is sufficient to warrant notifying user
                self.notify_no_message()
                self.message_received = False
                self.broadcast_missing = True
                self.shot_number = self.state = '--'
                self.fault_counter = 0
        except zmq.ZMQError as e:
            logging.critical(
                    'A ZeroMQ error occurred while in the listener loop: '
                    f'{e}'
            )
            self.close()
            raise
        except Exception as e:
            logging.critical(
                    f'An error occurred while in the listener loop: {e}'
            )
            self.close()
            raise

    def listener(self, stop_event):
        """
        Intercept the transmitted PLC data.

        Args
        ----
        stop_event (threading.Event):
            Event signaling for the termination of ZeroMQ processes.

        Notes
        -----
        The loop time is set for 1-s intervals because, with any higher
            rate of execution, the listener fails to pick up a broadcast
            more frequently. So, shorter loop intervals are unnecessary.
        """
        start_time = time.monotonic()  # reference to loop start
        loop_interval = 1.0  # s

        while not stop_event.is_set():
            self.listen_loop()

            # Allow sleep so that loop is conducted only every second exactly
            elapsed_time = (time.monotonic() - start_time) % loop_interval
            time_to_sleep = max(loop_interval - elapsed_time, 0.)
            stop_event.wait(time_to_sleep)

    def close(self):
        """Terminate ZeroMQ processes."""
        if self.subscriber:
            self.subscriber.close()
        self.context.term()

        self.message_received = False
        self.is_alive = False


def multithread_subscriber():
    """
    Call `LabVIEWSubscriber` in a multi-threaded application.

    Returns
    -------
    subscriber (LabVIEWSubscriber):
        Instance of the subscriber to the PLC-LabVIEW broadcast.
    thread (threading.Thread):
        Sub-thread for the broadcast listener.
    stop_event (threading.Event):
        Event signaling for the termination of the sub-thread.
    """
    stop_event = threading.Event()

    subscriber = LabVIEWSubscriber()
    if TEST_MODE:
        subscriber.state = 'IDLE'
        subscriber.shot_number = 'TEST'
        thread = threading.Thread(target = stop_event.wait, daemon = True)
        thread.start()
        return subscriber, thread, stop_event

    try:
        subscriber.connect()
    except zmq.ZMQError:
        return None, None, None

    thread = threading.Thread(
            target = subscriber.listener,
            args = (stop_event,),
            daemon = True
    )
    thread.start()

    return subscriber, thread, stop_event


# Local test for the listener (un-comment all)
#logging.basicConfig(level = logging.INFO)
#if __name__ == '__main__':
#    import sys
#    stop_event = threading.Event()
#    subscriber = LabVIEWSubscriber()
#    try:
#        subscriber.connect()
#    except zmq.ZMQError:
#        subscriber.close()
#        sys.exit(1)

#    try:
#        subscriber.listener(stop_event)
#    except KeyboardInterrupt:
#        stop_event.set()
#        subscriber.close()
#        sys.exit(0)
#    except Exception:
#        stop_event.set()
#        subscriber.close()
#        sys.exit(1)


# End
