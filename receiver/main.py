"""
Run the signal receiver for operating the MST programmable power supplies.

@author: C.I. Ortiz Salguero
(V1.0 July 2025)
(V2.0 December 25, 2026)
"""

import logging
import traceback

from .controller.main import Controller
from .model.main import Model
from .view.errors import ErrorHandler
from .view.main import View
from shared.labview_listener import multithread_subscriber


logging.basicConfig(
        level = logging.INFO,
        format = '%(asctime)s - %(levelname)s - %(message)s',
        datefmt = '%H:%M:%S'
)


if __name__ == '__main__':
    handler = ErrorHandler()
    logging.getLogger().addHandler(handler)
    subscriber, subscriber_thread, stop_event = multithread_subscriber()

    if subscriber is not None:
        try:
            view = View(handler)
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
        raise SystemExit(1)
