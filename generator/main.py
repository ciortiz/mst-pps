"""
Run the signal generator for operating the MST programmable power supplies.

@author: C.I. Ortiz Salguero
(V1.0 August 19, 2024)
(V2.0 December 25, 2026)
"""

import logging
import sys
import traceback

from generator.controller.main import Controller
from generator.model.main import Model
from generator.view.main import View
from shared.labview_listener import multithread_subscriber


logging.basicConfig(
        level = logging.WARNING,
        format = '%(asctime)s - %(levelname)s - %(message)s',
        datefmt = '%H:%M:%S'
)


if __name__ == '__main__':
    subscriber, subscriber_thread, stop_event = multithread_subscriber()

    if subscriber is not None:
        try:
            view = View()
            model = Model(subscriber=subscriber)
            controller = Controller(view, model)
        except Exception as e:
            logging.critical(f'An unexpected error has occurred: {e}')
            logging.critical(''.join(traceback.format_exc()))
        finally:
            stop_event.set()
            subscriber_thread.join()
            subscriber.close()
    else:
        logging.critical(
                'Failed to start the application because the PLC-LabVIEW'
                ' multicast cannot be intercepted. Exiting.'
        )
        sys.exit(1)


# End
