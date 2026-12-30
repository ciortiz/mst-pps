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
        status.view_status.after_cancel(status.timer)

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
        self.addCleanup(view.view_root.destroy)
        model = Model(self.subscriber)
        with patch.object(view, 'mainloop'):
            app = Controller(view, model)
            self.addCleanup(self.cancel_updates, app)
            controller = app.controller_commit
        view.view_root.update()
        self.assertIn('[TEST]', view.view_root.title())
        status = view.view_status
        status.update_dynamic_labels('--', '--')
        status.lockout_alert(False, False)
        for label in (
                status.label_dynamic_shot_number,
                status.label_dynamic_machine_state
        ):
            self.assertEqual(label['style'], 'Secondary.Danger.TLabel')
        button = view.view_commit.button_commit
        separator = view.commit_separator
        clear = view.button_panel.button_clear
        above = separator.winfo_rooty() - clear.winfo_rooty()
        below = button.winfo_rooty() - separator.winfo_rooty()
        self.assertEqual(
                above - clear.winfo_height(), below - separator.winfo_height()
        )
        self.check_help(
                view.view_root, view.view_root.menubar,
                'Signal generator operator guide'
        )
        view.view_root.help_menu.invoke('Hardware info')
        view.view_root.update()
        view.view_root.children['hardware'].destroy()
        self.assertIsNone(view.view_plot.mpl_canvas.toolbar)
        self.assertEqual(
                view.button_panel.button_revert.cget('text'), 'Previous'
        )
        for page in (view.RFP_page, view.tokamak_page):
            view.notebook_waveforms.select(page.frame_basic.master.master)
            view.view_root.update()
            self.assertTrue(page.frame_advanced.winfo_ismapped())
            self.assertNotIn('var_bias_start', page.parameters)
        tokamak = view.tokamak_page
        tokamak.var_BP_waveform_end.set(95.)
        app.controller_tokamak.preview_waveforms()
        self.assertIn('core-cocking', tokamak.label_notice.cget('text'))
        self.assertFalse(model.commit_is_needed)
        tokamak.set_to_default()

        root = view.view_root
        root.show_hide.invoke('BT plot')
        self.assertEqual(
                root.show_hide.entrycget('BP plot', 'state'), 'disabled'
        )
        root.show_hide.invoke('BT plot')
        zoom = app.controller_plot.zoom()
        root.update()
        self.assertFalse(zoom.notice.winfo_ismapped())
        zoom.var_min_time.set(1.)
        zoom.var_max_time.set('1.')
        root.update()
        self.assertFalse(zoom.notice['text'])
        self.assertTrue(zoom.button_done.instate(['disabled']))
        zoom.entries[1].event_generate('<FocusOut>')
        self.assertIn('distinct', zoom.notice['text'])
        zoom.var_min_time.set(-15.)
        root.update()
        self.assertIn('Keep times within', zoom.notice['text'])
        zoom.entries[0].event_generate('<FocusOut>')
        root.update()
        self.assertTrue(zoom.notice.winfo_ismapped())
        self.assertTrue(zoom.button_done.instate(['disabled']))
        self.assertIn('Keep times within', zoom.notice['text'])
        self.assertEqual(zoom.entries[0]['style'], 'Invalid.TEntry')
        zoom.var_min_time.set(5.272)
        zoom.entries[0].event_generate('<FocusOut>')
        root.update()
        self.assertFalse(zoom.button_done.instate(['disabled']))
        self.assertEqual(float(zoom.entries[0].get()), 5.3)
        self.assertFalse(zoom.notice.winfo_ismapped())
        zoom.var_min_time.set(10.)
        zoom.var_max_time.set(5.)
        zoom.done()
        self.assertEqual(view.view_plot.x_limit, (5., 10.))

        text = view.field_entries.text_BT_primary
        for editor in view.field_entries.text_list:
            editor.delete('1.0', 'end')
            editor.insert('1.0', '-14.0, -26.39999')
            view.view_root.update_idletasks()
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
        button = view.view_commit.button_commit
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
            view.view_root.update()
            self.assertEqual(text.winfo_geometry(), before)
            self.assertEqual(int(text['highlightthickness']), 2)
            self.assertEqual(
                    text['highlightcolor'], view.cosmetics.colors['primary']
            )
            text.delete('1.0', 'end')
            text.insert('1.0', 'bad')
            controller.commit_candidates()  # before Tk processes <<Modified>>
            self.assertEqual(common.read_bytes(), b'')
            view.view_root.update()
            self.assertTrue(button.instate(['disabled']))
            opposite.focus_set()
            view.view_root.update()
            self.assertEqual(text.validation, 'syntax failure')
            self.assertTrue(view.label_notice.cget('text'))
            self.assertFalse(model.temp_state.bt_wave[:, 1].any())

            for current in (1., 2.):
                text.focus_set()
                view.view_root.update()
                text.delete('1.0', 'end')
                text.insert('1.0', f'-14,0\n0,{current}\n106,0')
                view.view_root.update()
                self.assertTrue(button.instate(['disabled']))
                before = common.read_bytes()
                button.event_generate('<ButtonPress-1>', x = 5, y = 5)
                view.view_root.update()
                button.event_generate('<ButtonRelease-1>', x = 5, y = 5)
                view.view_root.update()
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
        self.addCleanup(view.view_root.destroy)
        model = Model(self.subscriber)
        with patch.object(view, 'mainloop'):
            app = Controller(view, model)
            self.addCleanup(self.cancel_updates, app)
        view.view_root.update()
        root = view.view_root
        page = view.RFP_page
        root.load.invoke('MDSplus')
        root.update()
        dialog = root.grab_current()
        for invalid in ('-', '.', '0', '1.5', '-23', '1e3', '12345678901'):
            dialog.number.insert(0, invalid)
            self.assertEqual(dialog.number.get(), '')
        dialog.number.insert(0, '1260231001')
        root.update()
        self.assertTrue(dialog.button_done.instate(['disabled']))
        dialog.number.replace_value('1250101001')
        root.update()
        self.assertFalse(dialog.button_done.instate(['disabled']))
        self.assertEqual(dialog.channel.get(), 'Both')
        original = model.temp_state.bp_wave
        wave = model.temp_state.bt_wave.copy()
        wave[0, 1] = 1.
        dialog.channel.set('BT')
        with patch('generator.controller.files.load_shot') as load:
            load.return_value = [wave]
            dialog.done()
            root.after(350, root.quit)
            root.mainloop()
            load.assert_called_once_with(1250101001, 'BT')
        self.assertIs(model.temp_state.bp_wave, original)
        self.assertIs(model.temp_state.bt_wave, wave)
        link = page.settings_link
        link.event_generate('<Enter>')
        self.assertEqual(
                str(link['background']),
                view.cosmetics.colors['primary highlight']
        )
        link.event_generate('<Leave>')
        self.assertFalse(page.label_notice.winfo_ismapped())
        page.var_reversal_parameter.set(1.)
        page.var_bias_amplitude.set(100.)
        page.var_flattop_end.set(55.)
        root.update()
        self.assertIn('Keep F within', page.label_notice['text'])
        self.assertNotIn('before it ends', page.label_notice['text'])
        page.entry_reversal_parameter.event_generate('<FocusOut>')
        root.update()
        self.assertTrue(page.label_notice.winfo_ismapped())
        for text in ('Keep F within', 'BP bias', 'before it ends'):
            self.assertIn(text, page.label_notice['text'])
        self.assertEqual(
                page.entry_reversal_parameter['style'], 'Invalid.TEntry'
        )
        page.set_to_default()
        root.update()
        self.assertFalse(page.label_notice.winfo_ismapped())
        for tab in (app.controller_RFP, app.controller_tokamak):
            page = tab.page
            page.button_preview.invoke()
            self.assertTrue(page.button_previous.instate(['disabled']))
            page.checkbutton_oscillations.state = 1
            popup = tab.open_settings()
            self.assertIsNone(view.view_root.grab_current())
            view.view_root.update()
            self.assertTrue(popup.winfo_viewable())
            self.assertIs(view.view_root.grab_current(), popup)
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
            view.view_root.update()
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
            bp.entries['phase'].replace_value(1000000)
            root.update()
            self.assertTrue(popup.button_done.instate(['disabled']))
            popup.done()
            self.assertIn('[-2, 2]', popup.notice['text'])
            self.assertEqual(bp.entries['phase']['style'], 'Invalid.TEntry')
            self.assertEqual(profile.entries['low']['style'], 'Invalid.TEntry')
            bp.entries['phase'].replace_value(.123456)
            bp.entries['phase'].event_generate('<FocusOut>')
            self.assertEqual(float(bp.entries['phase'].get()), .12346)
            popup.done()
            self.assertIn('5000', popup.notice.cget('text'))
            profile.entries['low'].delete(0, 'end')
            profile.entries['low'].insert(0, '300.478')
            profile.entries['start'].replace_value(50.)
            bp.entries['start'].replace_value(50.)
            popup.done()
            for field in ('BT', 'BP'):
                self.assertIn(
                        f'Start {field} oscillations before ramp-down '
                        '(40.0 ms)',
                        popup.notice['text']
                )
            self.assertEqual(float(profile.entries['low'].get()), 300.48)
            profile.entries['start'].replace_value(15.)
            bp.entries['start'].replace_value(15.)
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
        view.view_root.operate.invoke('Arithmetic')
        view.view_root.update()
        popup = view.view_root.grab_current()
        self.assertTrue(popup.button_done.instate(['disabled']))
        self.assertEqual(popup.field.get(), 'BT primary')
        self.assertEqual(int(popup.amount['width']), 8)
        self.assertEqual(int(popup.start['width']), 5)
        popup.amount.insert(0, '1.000001')
        popup.amount.event_generate('<FocusOut>')
        self.assertEqual(float(popup.amount.get()), 1.)
        self.assertFalse(popup.notice['text'])
        popup.done()
        self.assertIn('finite numbers', popup.notice['text'])
        popup.start.insert(0, '-13.01')
        popup.stop.insert(0, '-14')
        root.update()
        self.assertFalse(popup.button_done.instate(['disabled']))
        popup.done()
        self.assertEqual(model.temp_state.bt_wave[0, 1], 1.)
        self.assertIs(original, model.temp_state.bp_wave)
        self.assertFalse(model.commit_state.bt_wave[:, 1].any())

    def test_magnetising_preview(self):
        import numpy as np

        from generator.controller.main import Controller
        from generator.model.main import Model
        from generator.view.main import View

        view = View()
        self.addCleanup(view.view_root.destroy)
        model = Model(self.subscriber)
        with patch.object(view, 'mainloop'):
            app = Controller(view, model)
        self.cancel_updates(app)
        root = view.view_root
        root.update()
        editor = app.controller_commit
        control = editor.magnetising
        panel = view.magnetising
        self.subscriber.last_broadcast = (1261215048, 'IDLE', 0)
        app.controller_RFP.preview_waveforms()
        with patch('generator.model.main.save_common'):
            editor.commit_candidates()
        panel.toggle.toggle()
        root.update()
        self.assertEqual(control.interval, (.6, 40.))
        self.assertEqual(control.baseline, 1261215048)
        control.poll()
        self.assertIsNone(control.future)
        original = model.commit_state
        signal = np.array([0., 100.]), np.array([1., 1.])
        with patch(
                'generator.controller.magnetising.read_current',
                return_value = signal
        ) as read:
            self.subscriber.last_broadcast = (1261216001, 'IDLE', 1)
            control.poll()
            control.future.result(timeout = 2)
            control.poll()
            read.assert_called_once_with(1261216001)
        self.assertIn('1261216001', panel.notice['text'])
        np.testing.assert_array_equal(
                original.bt_wave, model.temp_state.bt_wave
        )
        self.assertAlmostEqual(
                np.interp(10., *model.temp_state.bp_wave.T),
                np.interp(10., *original.bp_wave.T) + 1.
        )
        self.assertTrue(model.commit_is_needed)
        with patch('generator.model.main.save_common'):
            editor.commit_candidates()
        self.assertEqual(control.baseline, 1261216001)
        self.assertNotIn('Reference', panel.notice['text'])
        self.subscriber.last_broadcast = (1261216002, 'IDLE', 2)
        with patch(
                'generator.controller.magnetising.read_current',
                return_value = signal
        ):
            control.poll()
            control.future.result(timeout = 2)
            editor.zero_waveforms()
            control.poll()
        self.assertFalse(model.temp_state.bp_wave[:, 1].any())
        self.assertIsNone(control.reference)
        editor.legitimise_candidates(original.bt_wave, original.bp_wave)
        self.assertFalse(panel.valid)
        for entry, value in zip(panel.entries, (1., 20.)):
            entry.replace_value(value)
        root.update()
        self.assertTrue(panel.valid)
        self.assertEqual(control.interval, (1., 20.))
        control.published(1261216001)
        self.assertIsNone(control.baseline)
        panel.toggle.toggle()
        control.published(1261216002)
        self.subscriber.last_broadcast = (1261216003, 'IDLE', 3)
        panel.toggle.toggle()
        control.poll()
        self.assertIsNone(control.reference)
        self.assertIsNone(control.future)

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
            self.subscriber.message_received = False
            monitor.controller_root.update_tools()
            self.assertEqual(
                    root.tools.entrycget('Reset Generator', 'state'), 'disabled'
            )
            with patch.object(worker, 'confirm_forced_exit') as confirm, \
                    patch('receiver.controller.commit.os._exit') as terminate:
                confirm.return_value = False
                worker.shutdown()
                self.assertFalse(worker.closing)
                terminate.assert_not_called()
                confirm.return_value = True
                worker.shutdown()
                terminate.assert_called_once_with(1)
            self.subscriber.message_received = True
            self.subscriber.state = 'CHARGING (5 s)'
            with patch.object(worker, 'confirm_forced_exit') as confirm:
                confirm.return_value = False
                worker.shutdown()
                self.assertTrue(worker.waiting)
                worker.shutdown()
                self.assertFalse(worker.waiting)
                self.assertFalse(worker.closing)
            self.subscriber.state = 'IDLE'
            display.view_commit.configure_commit_panel('waiting')
            monitor.controller_root.update_tools()
            self.assertEqual(
                    root.tools.entrycget('Reset Generator', 'state'), 'normal'
            )
            panel = display.view_commit
            plot = display.view_plot
            self.assertIsNone(plot.mpl_canvas.toolbar)
            self.assertEqual(root.view_menu.index('end'), 0)
            self.assertEqual(root.view_menu.entrycget(0, 'label'), 'Zoom')
            self.assertEqual(
                    panel.label_progress.cget('text'), 'Awaiting data...'
            )
            self.assertIsNone(panel.timer)
            self.assertTrue(panel.button_commit.instate(['disabled']))
            panel.configure_commit_panel('ready')
            panel.button_commit.state(['active'])
            panel.lock_unlock_commit('ready', False, True)
            self.assertTrue(panel.button_commit.instate(['active']))
            self.assertIsNotNone(panel.timer)
            light = panel.light
            self.assertEqual(light.winfo_width(), light.winfo_height())
            self.assertEqual(light['style'], 'Warning.TProgressbar')
            self.assertEqual(float(light['value']), 1)
            panel.configure_commit_panel('uploading')
            self.assertEqual(light['style'], 'Success.TProgressbar')
            self.assertIsNotNone(panel.timer)
            panel.configure_commit_panel('waiting')
            self.assertIsNone(panel.timer)
            log = display.errors.text
            self.assertEqual(
                    log.get('1.0', 'end-1c'), 'No errors this session.'
            )
            display.errors.handler.messages.put(
                    '00:55:55 - ERROR - MDSplus shot failed'
            )
            root.after(250, root.quit)
            root.mainloop()
            self.assertNotIn('No errors this session.', log.get('1.0', 'end'))
            self.assertEqual(log['state'], 'disabled')
            self.assertEqual(log.get(*log.tag_ranges('prefix')),
                    '00:55:55 - ERROR -')
            log.event_generate('<Enter>')
            self.assertEqual(log['highlightbackground'], 'black')
            self.assertEqual(float(light['value']), 0)
            status = display.view_status
            self.assertIs(display.errors.master, root)
            self.assertEqual(status.frame_shot_number.grid_info()['row'], 0)
            self.assertEqual(status.frame_machine_state.grid_info()['row'], 0)
            self.assertEqual(display.errors.grid_info()['row'], 1)
            self.assertEqual(display.errors.winfo_width(), status.winfo_width())
            button = panel.button_commit
            progress = panel.frame_progress
            for column, widget in enumerate((progress, button)):
                x, _, width, _ = panel.grid_bbox(column, 0)
                self.assertAlmostEqual(
                        widget.winfo_x() + widget.winfo_width() / 2,
                        x + width / 2, delta = 1
                )
            self.assertAlmostEqual(
                    progress.winfo_y() + progress.winfo_height() / 2,
                    button.winfo_y() + button.winfo_height() / 2, delta = 1
            )
            edge = button.winfo_y() + button.winfo_height()
            self.assertEqual(panel.winfo_height() - edge, button.winfo_y())
            self.assertIn('MDSplus shot failed', log.get('1.0', 'end'))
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
            with patch.object(model, 'program', side_effect = OSError), \
                    patch.object(worker, 'confirm_forced_exit') as confirm, \
                    self.assertLogs(level = 'ERROR'):
                confirm.return_value = False
                worker.shutdown()
                wait_until(lambda: not worker.busy)
                confirm.assert_called_once()
                self.assertFalse(worker.closing)
                self.assertFalse(worker.zeroed)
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
