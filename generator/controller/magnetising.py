"""Prepare a single optional BP preview from the shot after publication."""

from concurrent.futures import Future
import logging
from threading import Thread
from time import monotonic

import numpy as np

from generator.model.magnetising import adjust_bp, read_current
from shared.validation import Validation, watch


class MagnetisingController:
    """Track the published demand separately from subsequent editor changes."""
    def __init__(self, editor):
        self.editor = editor
        self.model = editor.model
        self.panel = editor.view.magnetising
        self.panel.toggle.command = self.toggle
        self.baseline = None
        self.committed_interval = None
        self.interval = None
        self.future = None
        self.reference = None
        self.message = ''
        for entry in self.panel.entries:
            watch(entry, self.validate)

    def shot(self):
        """Ignore stale or non-numeric listener data."""
        subscriber = self.model.subscriber
        sample = subscriber.last_broadcast
        if subscriber.is_alive and subscriber.message_received and sample:
            number = str(sample[0]).strip()
            if number.isascii() and number.isdecimal() and int(number) > 0:
                return int(number)

    def set_interval(self, interval):
        """Use template timing or request both times for an unknown BP."""
        for entry, value in zip(self.panel.entries, interval or ('', '')):
            entry.replace_value(value)
        if self.baseline and not self.model.commit_is_needed:
            self.message = f'Waiting for a shot after {self.baseline}.'
        else:
            self.message = ''
        self.validate(editing = True)

    def validate(self, event = None, editing = False):
        """Treat an all-zero BP program as independent of compensation."""
        check = Validation(event, editing)
        entries = self.panel.entries
        start, stop = [check.time(entry) for entry in entries]
        if None not in (start, stop) and start >= stop:
            check.reject('Start the flat-top before its end.', *entries)
        self.interval = None
        if check.complete and not check.errors:
            self.interval = start, stop
        enabled = self.panel.toggle.state
        required = enabled and np.any(self.model.temp_state.bp_wave[:, 1])
        self.panel.valid = not required or self.interval is not None
        if not self.panel.valid:
            message = '\n'.join(check.errors) or 'Enter the plasma flat-top.'
        else:
            message = self.message if enabled else ''
        self.panel.notice.configure(text = message)
        self.editor.view.view_commit.sync_commit_state()

    def toggle(self):
        """Allow late activation only while still on the publication shot."""
        if self.panel.toggle.state:
            self.panel.interval.grid()
            if self.shot() != self.baseline:
                self.baseline = None
            self.arm()
        else:
            self.panel.interval.grid_remove()
            self.future = self.reference = None
            self.validate(editing = True)

    def published(self, baseline):
        """Discard any previous read only after a successful publication."""
        # Do not associate a shot that changed during publication.
        self.baseline = baseline if self.shot() == baseline else None
        self.committed_interval = self.interval
        self.arm()

    def arm(self):
        """Wait for a new shot without reading the current shot's tree."""
        self.future = self.reference = None
        self.message = 'Commit on a valid shot to start.'
        if self.baseline is not None:
            self.message = f'Waiting for a shot after {self.baseline}.'
        if not np.any(self.model.commit_state.bp_wave[:, 1]):
            self.baseline = None
            self.message = 'Commit a nonzero BP program to start.'
        self.validate(editing = True)

    def poll(self):
        """Collect a local read without blocking Tk or replacing new edits."""
        if not self.panel.toggle.state or self.editor.view.view_commit.busy:
            return
        if self.baseline is not None:
            shot = self.shot()
            if shot is None or shot <= self.baseline:
                return
            previous = self.baseline
            self.baseline = None
            # The three-digit shot counter restarts on a new run day.
            rollover = shot // 1000 > previous // 1000 and shot % 1000 == 1
            if shot != previous + 1 and not rollover:
                self.finish('Shot numbers skipped. Commit again to restart.')
                return
            self.reference_interval = self.interval
            self.reference = shot
            self.deadline = monotonic() + 30
            self.message = f'Reading MST shot {shot}...'
            self.validate(editing = True)

        if self.reference is None:
            return
        if (self.model.commit_is_needed or self.interval is None
                or self.interval != self.reference_interval
                or not all(t.is_updated for t in self.editor.texts)):
            self.finish('Adjustment skipped. Check BP edits and flat-top.')
            return
        if monotonic() >= self.deadline and (
                self.future is None or not self.future.done()):
            self.finish(f'Timed out reading MST shot {self.reference}.')
            return
        if self.future is None:
            self.future = Future()
            Thread(
                    target = self.read, args = (self.future, self.reference),
                    daemon = True
            ).start()
            return
        if not self.future.done():
            return
        if self.future.exception():
            # The listener can advance before the diagnostic is available.
            if monotonic() < self.deadline:
                self.future = None
                return
            logging.error('MST %s: %s', self.reference, self.future.exception())
            self.finish(f'Cannot read MST shot {self.reference}.')
            return

        state = self.model.commit_state
        try:
            wave, clipped = adjust_bp(
                    state.bp_wave, self.interval, *self.future.result()
            )
        except ValueError as error:
            self.finish(f'Shot {self.reference}: {error}')
            return
        message = f'Reference shot {self.reference}'
        if wave is state.bp_wave:
            message += ' (BP unchanged)'
        else:
            self.editor.legitimise_candidates(
                    state.bt_wave.copy(), wave, interval = self.interval
            )
        if clipped:
            message += ' (BP clipped)'
        self.finish(message)

    def finish(self, message):
        """Consume the reference once, including on failure."""
        self.future = self.reference = None
        self.message = message
        self.validate(editing = True)

    @staticmethod
    def read(future, shot):
        """Keep MDSplus I/O on a worker that never interacts with Tk."""
        try:
            future.set_result(read_current(shot))
        except Exception as error:
            future.set_exception(error)


# End
