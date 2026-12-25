"""Exercise both GUIs against isolated test files on a Tk display."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from constants import ConstantsGenerator
from shared.config import TEST_MODE
from shared.labview_listener import multithread_subscriber


@unittest.skipUnless(
        TEST_MODE and os.getenv('DISPLAY'), 'Requires test mode and a display'
)
class InterfaceTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.data = Path(directory.name)
        for key in ('SAVE_DIR', 'RFP_PREV_DIR', 'TOKAMAK_PREV_DIR'):
            self.enterContext(patch.object(
                    ConstantsGenerator, key, str(self.data / key)
            ))
        self.subscriber, thread, stop = multithread_subscriber()
        self.addCleanup(self.subscriber.close)
        self.addCleanup(thread.join)
        self.addCleanup(stop.set)

    def cancel_updates(self, app):
        status = app.controller_status
        status.display.master.after_cancel(status.timer)

    def check_help(self, root, menu, title):
        """Check that Help opens the correct read-only guide."""
        menu.nametowidget(menu.entrycget('Help', 'menu')).invoke('Guide')
        root.update()
        dialog = root.children['help']
        frame = dialog.winfo_children()[0]
        body = next(
                child for child in frame.winfo_children()
                if child.winfo_class() == 'Text'
        )
        self.assertEqual(body.cget('state'), 'disabled')
        self.assertIn(title, body.get('1.0', 'end'))
        menu.nametowidget(menu.entrycget('Help', 'menu')).invoke('Guide')
        self.assertIs(root.children['help'], dialog)
        dialog.destroy()

    def test_program(self):
        import numpy as np

        from generator.controller.main import Controller
        from generator.model.main import Model
        from generator.view.main import View
        from receiver.model.main import Model as Reader

        view = View()
        self.addCleanup(view.root.destroy)
        model = Model(self.subscriber)
        with patch.object(view, 'mainloop'):
            app = Controller(view, model)
            self.addCleanup(self.cancel_updates, app)
            controller = app.controller_commit
        view.root.update()
        self.assertIn('[TEST]', view.root.title())
        button = view.commit_panel.button_commit
        separator = view.commit_separator
        clear = view.button_panel.button_clear
        above = separator.winfo_rooty() - clear.winfo_rooty()
        below = button.winfo_rooty() - separator.winfo_rooty()
        self.assertEqual(
                above - clear.winfo_height(), below - separator.winfo_height()
        )
        self.check_help(
                view.root, view.menubar.menubar,
                'Signal generator operator guide'
        )
        view.menubar.help_menu.invoke('Hardware info')
        view.root.update()
        view.root.children['hardware'].destroy()
        self.assertIsNone(view.magnetics_plot.mpl_canvas.toolbar)
        self.assertEqual(
                view.button_panel.button_revert.cget('text'), 'Previous'
        )
        for page in (view.RFP_page, view.tokamak_page):
            view.notebook_waveforms.select(page.frame_basic.master.master)
            view.root.update()
            self.assertTrue(page.frame_advanced.winfo_ismapped())
            self.assertNotIn('var_bias_start', page.parameters)
        tokamak = view.tokamak_page
        tokamak.var_BP_waveform_end.set(95.)
        with patch('tkinter.messagebox.showerror') as error:
            app.controller_tokamak.preview_waveforms()
            error.assert_called_once()
        self.assertFalse(model.commit_is_needed)
        tokamak.set_to_default()

        from generator.view.plot import ZoomControls
        zoom = ZoomControls(view, view.magnetics_plot)
        zoom.var_min_time.set(10.)
        zoom.var_max_time.set(5.)
        zoom.done()
        self.assertEqual(view.magnetics_plot.x_limit, (5., 10.))

        text = view.field_entries.text_BT_primary
        for editor in view.field_entries.text_list:
            editor.delete('1.0', 'end')
            editor.insert('1.0', '-14.0, -26.39999')
            view.root.update_idletasks()
            self.assertEqual(editor.xview(), (0., 1.))
        controller.clear_candidates()
        for value, result in (
                ('bad', 'syntax failure'),
                ('0,1\n0,2', 'order failure'),
                ('0,27', 'limits failure'),
                ('0,1.23456', 'success')
        ):
            text.delete('1.0', 'end')
            text.insert('1.0', value)
            text.focus_out_validator()
            self.assertEqual(text.validation, result)
        controller.clear_candidates()
        common = self.data / 'common.csv'
        common.touch()
        target = 'constants.ConstantsShared.COMMON_FILE'
        self.enterContext(patch(target, common))
        reader = Reader(self.subscriber, common)
        button = view.commit_panel.button_commit
        opposite = view.field_entries.text_BP_primary
        self.assertEqual(button.cget('style'), 'Success.TButton')
        editor = view.frame_field_entries.master
        notebook = view.notebook_waveforms
        plot = view.frame_magnetics_plot
        self.assertIs(editor.master, view.frame_right)
        bt = view.field_entries.frame_BT_primary
        bp = view.field_entries.frame_BP_primary
        self.assertEqual(bt.winfo_rootx(), editor.winfo_rootx())
        self.assertEqual(bp.winfo_x() - bt.winfo_width(), 48)
        self.assertEqual(bp.winfo_x() + bp.winfo_width(), editor.winfo_width())
        self.assertEqual(notebook.winfo_width(), notebook.winfo_reqwidth())
        for panel in (notebook, editor):
            self.assertEqual(separator.winfo_rootx(), panel.winfo_rootx())
            self.assertEqual(separator.winfo_width(), panel.winfo_width())
        previous = view.button_panel.button_revert
        gap = previous.winfo_rootx() - clear.winfo_rootx() - clear.winfo_width()
        self.assertEqual(gap, 48)
        self.assertGreater(
                editor.winfo_y(), notebook.winfo_y() + notebook.winfo_height()
        )
        self.assertGreater(
                button.winfo_rooty(),
                editor.winfo_rooty() + editor.winfo_height()
        )
        self.assertEqual(
                plot.winfo_y() + plot.winfo_height(),
                view.frame_left.winfo_height() - 10
        )
        with patch('tkinter.messagebox.showinfo') as info, patch(
                'tkinter.messagebox.showerror', side_effect = AssertionError
        ):
            controller.zero_waveforms()
            before = text.winfo_geometry()
            text.focus_force()
            view.root.update()
            self.assertEqual(text.winfo_geometry(), before)
            self.assertEqual(int(text['highlightthickness']), 2)
            self.assertEqual(
                    text['highlightcolor'], view.cosmetics.colors['primary']
            )
            text.delete('1.0', 'end')
            text.insert('1.0', 'bad')
            controller.commit_candidates()  # before Tk processes <<Modified>>
            self.assertEqual(common.read_bytes(), b'')
            view.root.update()
            self.assertTrue(button.instate(['disabled']))
            opposite.focus_set()
            view.root.update()
            self.assertEqual(text.validation, 'syntax failure')
            self.assertTrue(view.label_notice.cget('text'))
            self.assertFalse(model.temp_state.bt_wave[:, 1].any())

            for current in (1., 2.):
                text.focus_set()
                view.root.update()
                text.delete('1.0', 'end')
                text.insert('1.0', f'-14,0\n0,{current}\n106,0')
                view.root.update()
                self.assertTrue(button.instate(['disabled']))
                before = common.read_bytes()
                button.event_generate('<ButtonPress-1>', x = 5, y = 5)
                view.root.update()
                button.event_generate('<ButtonRelease-1>', x = 5, y = 5)
                view.root.update()
                self.assertEqual(common.read_bytes(), before)
                self.assertEqual(model.temp_state.bt_wave[1, 1], current)
                self.assertFalse(view.label_notice.cget('text'))
                self.assertFalse(button.instate(['disabled']))
                button.invoke()
                self.assertEqual(model.commit_state.bt_wave[1, 1], current)
                self.assertTrue(button.instate(['disabled']))
            info.assert_not_called()
            view.button_panel.button_revert.invoke()
            self.assertEqual(model.temp_state.bt_wave[1, 1], 1.)
            view.button_panel.button_clear.invoke()
            self.assertEqual(model.temp_state.bt_wave[1, 1], 2.)

            for template in (app.controller_RFP, app.controller_tokamak):
                template.preview_waveforms()
                template.clear_changes()
                controller.update_candidates()
                path = str(self.data / 'SAVE_DIR' / 'example.csv')
                dialog = 'tkinter.filedialog.asksaveasfilename'
                with patch(dialog, return_value = path):
                    controller.save_file()
                controller.zero_waveforms()
                dialog = 'tkinter.filedialog.askopenfilename'
                with patch(dialog, return_value = path):
                    controller.load_file()
                self.assertGreater(len(model.temp_state.bt_wave), 2)
                controller.commit_candidates()
                self.assertTrue(reader.has_new_data())
                for field in ('bt_wave', 'bp_wave'):
                    np.testing.assert_array_equal(
                            getattr(reader.model_commit.candidate_state, field),
                            getattr(model.temp_state, field)
                    )
                controller.clear_candidates()
                controller.revert_candidates()
            controller.zero_waveforms()

    def test_operations(self):
        from generator.controller.main import Controller
        from generator.model.main import Model
        from generator.model.templates import load_parameters
        from generator.view.main import View

        view = View()
        self.addCleanup(view.root.destroy)
        model = Model(self.subscriber)
        with patch.object(view, 'mainloop'):
            app = Controller(view, model)
            self.addCleanup(self.cancel_updates, app)
        view.root.update()
        for tab in (app.controller_RFP, app.controller_tokamak):
            page = tab.page
            page.button_preview.invoke()
            self.assertTrue(page.button_previous.instate(['disabled']))
            page.checkbutton_oscillations.state = 1
            popup = tab.open_settings()
            self.assertIsNone(view.root.grab_current())
            view.root.update()
            self.assertTrue(popup.winfo_viewable())
            self.assertIs(view.root.grab_current(), popup)
            color = view.cosmetics.lookup(
                    'ReadOnly.TCombobox', 'bordercolor', ('readonly', 'focus')
            )
            self.assertEqual(color, view.cosmetics.colors['primary'])
            for label in popup.labels.values():
                self.assertTrue(label.cget('text').endswith(':'))
            profile = popup.profiles['BT']
            self.assertEqual(int(profile.entries['start']['width']), 5)
            if page.mode == 'Tokamak':
                self.assertEqual(float(profile.entries['initial'].get()), 10.)
                self.assertEqual(profile.values()['initial'], .1)
            profile.shape.set('Triangle')
            profile.shape.event_generate('<<ComboboxSelected>>')
            view.root.update()
            bp = popup.profiles['BP']
            self.assertIs(profile.shape.master, bp.shape.master)
            self.assertTrue(profile.entries['delay'].winfo_ismapped())
            self.assertFalse(profile.entries['phase'].winfo_ismapped())
            self.assertTrue(bp.entries['phase'].winfo_ismapped())
            self.assertFalse(bp.entries['delay'].winfo_ismapped())
            for key in ('phase', 'delay'):
                self.assertTrue(popup.labels[key].winfo_ismapped())
            profile.entries['low'].delete(0, 'end')
            profile.entries['low'].insert(0, '5001')
            popup.done()
            self.assertIn('5000', popup.notice.cget('text'))
            profile.entries['low'].delete(0, 'end')
            profile.entries['low'].insert(0, '300')
            popup.done()
            self.assertFalse(popup.winfo_exists())
            page.button_preview.invoke()
            self.assertTrue(250 < len(model.temp_state.bt_wave) < 270)
            page.button_previous.invoke()
            self.assertFalse(page.checkbutton_oscillations.state)
            page.button_clear.invoke()
            self.assertTrue(page.checkbutton_oscillations.state)
            self.assertEqual(tab.settings['BT']['shape'], 'Triangle')
            self.assertEqual(
                    load_parameters(page.prev_dir, page.parameters), tab.history
            )

        self.assertIsNot(
                app.controller_RFP.settings, app.controller_tokamak.settings
        )
        original = model.temp_state.bp_wave
        view.menubar.operate.invoke('Arithmetic')
        view.root.update()
        popup = view.root.grab_current()
        self.assertEqual(popup.field.get(), 'BT primary')
        self.assertEqual(int(popup.amount['width']), 8)
        self.assertEqual(int(popup.start['width']), 5)
        popup.amount.insert(0, '1')
        popup.start.insert(0, '-14')
        popup.stop.insert(0, '-13')
        popup.done()
        self.assertEqual(model.temp_state.bt_wave[0, 1], 1.)
        self.assertIs(original, model.temp_state.bp_wave)
        self.assertFalse(model.commit_state.bt_wave[:, 1].any())

    def test_monitor(self):
        import time

        from receiver.controller.main import Controller as Monitor
        from receiver.model.commit import CommitModel
        from receiver.model.main import Model as Reader
        from receiver.view.main import View as Display

        common = self.data / 'common.csv'
        common.touch()
        reader = Reader(self.subscriber, common)
        display = Display()
        root = display.view_root
        files = (self.data / 'bt.bin', self.data / 'bp.bin')
        write = CommitModel.write_waveform_data
        uploads = []

        def save(model):
            write(model, *files)
            uploads.append(tuple(path.read_bytes() for path in files))

        def wait_until(done):
            deadline = time.monotonic() + 5
            while not done():
                self.assertLess(time.monotonic(), deadline)
                root.update()
                time.sleep(.01)

        with patch('socket.create_connection', side_effect = AssertionError), \
                patch.object(CommitModel, 'write_waveform_data', save):
            with patch.object(display, 'mainloop'):
                monitor = Monitor(display, reader)
            worker = monitor.controller_commit
            wait_until(lambda: not worker.busy)
            self.check_help(
                    root, root.menubar, 'Signal receiver operator guide'
            )
            panel = display.view_commit
            plot = display.view_plot
            self.assertIsNone(plot.mpl_canvas.toolbar)
            self.assertEqual(root.view_menu.index('end'), 0)
            self.assertEqual(root.view_menu.entrycget(0, 'label'), 'Zoom')
            self.assertEqual(
                    panel.label_progress.cget('text'), 'Awaiting data...'
            )
            self.assertEqual(float(panel.progressbar_progress['value']), 0)
            self.assertTrue(panel.button_commit.instate(['disabled']))
            panel.configure_commit_panel('ready')
            panel.button_commit.state(['active'])
            panel.lock_unlock_commit('ready', False, True)
            self.assertTrue(panel.button_commit.instate(['active']))
            self.assertEqual(str(panel.label_progress['anchor']), 'center')
            bar = panel.progressbar_progress
            label = panel.label_progress
            self.assertLess(bar.winfo_width(), label.winfo_width())
            self.assertAlmostEqual(
                    bar.winfo_x() + bar.winfo_width() / 2,
                    label.winfo_x() + label.winfo_width() / 2, delta = 1
            )
            panel.configure_commit_panel('waiting')
            left = panel.frame_progress.winfo_x()
            right = panel.winfo_width() - (
                    panel.button_commit.winfo_x() +
                    panel.button_commit.winfo_width()
            )
            self.assertEqual(left, right)
            zoom = monitor.controller_plot.zoom()
            zoom.var_min_time.set(12.)
            zoom.var_max_time.set(12.)
            zoom.done()
            self.assertTrue(zoom.notice.cget('text'))
            zoom.var_max_time.set(-3.)
            zoom.done()
            self.assertEqual(plot.axes.get_xlim(), (-3., 12.))
            model = reader.model_commit
            self.assertTrue(model.confirmed)
            model.commit_status = 'ready'
            model.candidate_state.bt_wave[0, 1] = 1.
            model.candidate_state.bp_wave[0, 1] = -2.
            worker.upload_data()
            wait_until(lambda: not worker.busy)
            self.assertEqual(plot.twin_axes.get_xlim(), (-3., 12.))
            self.assertEqual(
                    panel.label_progress.cget('text'), 'Upload complete!'
            )
            zoom = monitor.controller_plot.zoom()
            zoom.reset()
            zoom.done()
            self.assertEqual(plot.axes.get_xlim(), (-14., 106.))
            # Simulate a publication that has not yet been polled.
            data = 'BT,I,BP,I\n-14,1,-14,-2\n106,0,106,0\n'
            common.write_text(data)
            monitor.controller_root.reset()
            root.update()
            reset = root.grab_current()
            self.assertIn('Resetting', reset.label.cget('text'))
            wait_until(lambda: not worker.busy)
            self.assertFalse(model.candidate_state.bt_wave[:, 1].any())
            self.assertFalse(model.candidate_state.bp_wave[:, 1].any())
            self.assertEqual(model.commit_status, 'waiting')
            self.assertFalse(reader.has_new_data())
            self.assertTrue(panel.button_commit.instate(['disabled']))
            worker.upload_data()
            self.assertFalse(worker.busy)
            common.write_text(data)
            plot.after_cancel(monitor.file_timer)
            monitor.async_poll_common()
            self.assertEqual(model.commit_status, 'ready')
            self.assertEqual(model.candidate_state.bt_wave[0, 1], 1.)
            worker.upload_data()
            monitor.controller_root.exit()
            wait_until(lambda: worker.zeroed)
            self.assertEqual(len(uploads), 5)
            for index in (0, 2, 4):
                self.assertEqual(uploads[index], (bytes(2400), bytes(2400)))
            for index in (1, 3):
                self.assertTrue(all(any(data) for data in uploads[index]))
            # Allow the normal shutdown callback to destroy the root.
            if root.tk.call('info', 'commands', '.'):
                wait_until(lambda: not root.tk.call('info', 'commands', '.'))
