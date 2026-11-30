"""Launcher checks use disposable files and subprocesses, never an npm install."""
import importlib.util
import errno
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('atlas_start', Path(__file__).resolve().parents[1] / 'start.py')
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


class LauncherTests(unittest.TestCase):
    def test_restart_stops_only_a_verified_atlas_listener(self):
        busy = OSError(errno.EADDRINUSE, 'busy')
        with patch.object(launcher, 'available_port', side_effect=[busy, None]), \
                patch.object(launcher, 'listening_pids', return_value={123}), \
                patch.object(launcher, 'is_atlas_server', return_value=True), \
                patch.object(launcher.os, 'kill') as kill, redirect_stdout(StringIO()):
            launcher.restart_existing_server('127.0.0.1', 5173)
            kill.assert_called_once_with(123, launcher.signal.SIGTERM)

    def test_restart_never_stops_unrelated_or_unidentified_listeners(self):
        for pids, verified in [({123}, False), (set(), True), ({123, 456}, False)]:
            with self.subTest(pids=pids), \
                    patch.object(launcher, 'available_port', side_effect=OSError(errno.EADDRINUSE, 'busy')), \
                    patch.object(launcher, 'listening_pids', return_value=pids), \
                    patch.object(launcher, 'is_atlas_server', return_value=verified), \
                    patch.object(launcher.os, 'kill') as kill:
                with self.assertRaisesRegex(OSError, 'No process was stopped'):
                    launcher.restart_existing_server('127.0.0.1', 5173)
                kill.assert_not_called()

    def test_non_conflict_bind_errors_do_not_trigger_restart(self):
        with patch.object(launcher, 'available_port', side_effect=PermissionError(errno.EACCES, 'denied')), \
                patch.object(launcher, 'listening_pids') as lookup:
            with self.assertRaises(PermissionError):
                launcher.restart_existing_server('127.0.0.1', 5173)
            lookup.assert_not_called()

    @unittest.skipUnless(sys.platform.startswith('linux'), 'Linux process identity test')
    def test_process_identity_and_listener_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / 'project'
            (project / 'node_modules/.bin').mkdir(parents=True)
            vite = project / 'node_modules/.bin/vite'
            vite.touch()
            node = root / 'node'
            node.touch()
            proc = root / 'proc'
            (proc / 'net').mkdir(parents=True)
            (proc / 'net/tcp').write_text('header\n 0: 0100007F:1435 00000000:0000 0A 0:0 00:0 0 1000 0 444\n')
            process = proc / '123'
            (process / 'fd').mkdir(parents=True)
            (process / 'fd/3').symlink_to('socket:[444]')
            (process / 'exe').symlink_to(node)
            (process / 'cwd').symlink_to(project)
            (process / 'cmdline').write_bytes(os.fsencode(node) + b'\0' + os.fsencode(vite) + b'\0')
            with patch.object(launcher, 'PROC', proc), patch.object(launcher, 'ROOT', project):
                self.assertEqual(launcher.listening_pids(5173), {123})
                self.assertEqual(launcher.listening_pids(5174), set())
                self.assertTrue(launcher.is_atlas_server(123))
                (process / 'cmdline').write_bytes(os.fsencode(node) + b'\0other-server.js\0')
                self.assertFalse(launcher.is_atlas_server(123))
                (process / 'cmdline').write_bytes(os.fsencode(node) + b'\0' + os.fsencode(vite) + b'\0')
                (process / 'cwd').unlink()
                (process / 'cwd').symlink_to(root)
                self.assertFalse(launcher.is_atlas_server(123))
                (proc / 'net/tcp').write_text('header\n 0: 0100007F:1435 00000000:0000 0A 0:0 00:0 0 1000 0 999\n')
                self.assertEqual(launcher.listening_pids(5173), set())

    def test_inventory_detects_missing_and_changed_dependencies(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertFalse(launcher.dependencies_ready(root))
            packages = {'node_modules/vite': {'version': '7.3.8'}, 'node_modules/optional': {'version': '1', 'optional': True}}
            (root / 'package-lock.json').write_text(json.dumps({'packages': packages}))
            (root / 'node_modules/.bin').mkdir(parents=True)
            (root / ('node_modules/.bin/vite.cmd' if os.name == 'nt' else 'node_modules/.bin/vite')).touch()
            inventory = root / 'node_modules/.package-lock.json'
            inventory.write_text(json.dumps({'packages': {'node_modules/vite': {'version': '7.3.8'}}}))
            self.assertTrue(launcher.dependencies_ready(root))
            inventory.write_text(json.dumps({'packages': {'node_modules/vite': {'version': '7.3.8'}, 'node_modules/optional': {'version': '0'}}}))
            self.assertFalse(launcher.dependencies_ready(root))
            inventory.write_text(json.dumps({'packages': {'node_modules/vite': {'version': '7.1.0'}}}))
            self.assertFalse(launcher.dependencies_ready(root))
            inventory.write_text('{')
            self.assertFalse(launcher.dependencies_ready(root))

    def test_supported_node_versions(self):
        for version, supported in [('v18.20.0', False), ('v20.18.0', False), ('v20.19.0', True),
                                   ('v21.7.0', False), ('v22.11.0', False), ('v22.12.0', True), ('v24.0.0', True)]:
            with self.subTest(version=version), patch.object(launcher.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, stdout=version)):
                if supported:
                    launcher.check_node('node')
                else:
                    with self.assertRaises(ValueError):
                        launcher.check_node('node')

    def test_exit_code_is_preserved(self):
        self.assertEqual(launcher.run([sys.executable, '-c', 'raise SystemExit(7)']), 7)

    @unittest.skipUnless(os.name == 'posix', 'POSIX process group test')
    def test_shutdown_stops_the_server_and_its_child(self):
        with tempfile.TemporaryDirectory() as directory:
            pidfile = Path(directory) / 'child.pid'
            program = 'import subprocess,sys,time,pathlib; p=subprocess.Popen([sys.executable,"-c","import time;time.sleep(60)"]);pathlib.Path(sys.argv[1]).write_text(str(p.pid));time.sleep(60)'
            process = subprocess.Popen([sys.executable, '-c', program, str(pidfile)], start_new_session=True)
            try:
                import time
                deadline = time.monotonic() + 5
                while not pidfile.exists() and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertTrue(pidfile.exists())
                child = int(pidfile.read_text())
                launcher.stop(process)
                self.assertIsNotNone(process.poll())
                # A reaped or zombie child has stopped executing; both are valid
                # while the OS finishes orphan cleanup after the parent exits.
                status = Path(f'/proc/{child}/stat')
                deadline = time.monotonic() + 2
                while status.exists():
                    try:
                        state = status.read_text().split()[2]
                    except FileNotFoundError:
                        break
                    if state == 'Z':
                        break
                    self.assertLess(time.monotonic(), deadline, 'Child process did not stop')
                    time.sleep(0.02)
            finally:
                launcher.stop(process)


if __name__ == '__main__':
    unittest.main()
