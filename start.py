#!/usr/bin/env python3
"""Install missing dependencies and run the local Broken Atlas course."""
from __future__ import annotations

import argparse
import errno
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen
import webbrowser

ROOT = Path(__file__).resolve().parent
PROC = Path('/proc')


def dependencies_ready(root: Path) -> bool:
    """Compare npm's installed-package inventory with the committed lockfile."""
    try:
        wanted = json.loads((root / 'package-lock.json').read_text())['packages']
        installed = json.loads((root / 'node_modules/.package-lock.json').read_text())['packages']
        vite = root / ('node_modules/.bin/vite.cmd' if os.name == 'nt' else 'node_modules/.bin/vite')
        return vite.is_file() and all(
            name in installed and package.get('version') == installed[name].get('version')
            for name, package in wanted.items()
            if name and (not package.get('optional') or name in installed)
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def check_node(node: str) -> None:
    version = subprocess.run([node, '--version'], check=True, capture_output=True, text=True).stdout.strip()
    try:
        parts = tuple(int(part) for part in version.lstrip('v').split('.')[:3])
    except ValueError:
        raise ValueError(f'Cannot read Node.js version: {version}') from None
    if not (len(parts) == 3 and ((parts[0] == 20 and parts >= (20, 19, 0)) or parts >= (22, 12, 0))):
        raise ValueError(f'Node.js {version} is unsupported. Install Node.js 20.19+ or 22.12+.')


def available_port(host: str, port: int) -> None:
    address = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)[0]
    with socket.socket(address[0], address[1], address[2]) as listener:
        if os.name != 'nt':
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            listener.bind(address[4])
        except OSError as error:
            raise OSError(error.errno, f'Cannot use {host}:{port}: {error.strerror}. Choose --port for another port.') from error


def listening_pids(port: int) -> set[int]:
    """Find Linux listener owners without requiring lsof or another dependency."""
    sockets = set()
    for table in ['tcp', 'tcp6']:
        try:
            rows = (PROC / 'net' / table).read_text().splitlines()[1:]
        except OSError:
            continue
        for row in rows:
            fields = row.split()
            if len(fields) >= 10 and fields[3] == '0A' and int(fields[1].rsplit(':', 1)[1], 16) == port:
                sockets.add(f'socket:[{fields[9]}]')
    if not sockets:
        return set()
    pids, found = set(), set()
    for process in PROC.iterdir():
        if not process.name.isdigit():
            continue
        try:
            for descriptor in (process / 'fd').iterdir():
                try:
                    target = os.readlink(descriptor)
                except OSError:
                    continue
                if target in sockets:
                    pids.add(int(process.name))
                    found.add(target)
        except OSError:
            continue
    # If any listener cannot be identified, do not stop the identifiable subset.
    return pids if found == sockets else set()


def is_atlas_server(pid: int) -> bool:
    """Require this user, checkout, Node executable, and exact Vite entrypoint."""
    process = PROC / str(pid)
    try:
        if process.stat().st_uid != os.getuid() or (process / 'cwd').resolve(strict=True) != ROOT:
            return False
        if (process / 'exe').resolve(strict=True).name not in {'node', 'nodejs'}:
            return False
        arguments = (process / 'cmdline').read_bytes().split(b'\0')
        return len(arguments) > 1 and (ROOT / os.fsdecode(arguments[1])).resolve() == (ROOT / 'node_modules/.bin/vite').resolve()
    except (OSError, ValueError):
        return False


def restart_existing_server(host: str, port: int) -> None:
    try:
        available_port(host, port)
        return
    except OSError as error:
        if error.errno != errno.EADDRINUSE:
            raise
    pids = listening_pids(port)
    if not pids or not all(is_atlas_server(pid) for pid in pids):
        raise OSError(errno.EADDRINUSE, f'Port {port} is occupied by an unrelated or unverified process. No process was stopped. Choose --port.')
    print(f'Restarting the existing Broken Atlas server on port {port}…', flush=True)
    for pid in pids:
        # Recheck immediately before signaling in case the process exited.
        if not is_atlas_server(pid):
            continue
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    deadline = time.monotonic() + 10
    while True:
        try:
            available_port(host, port)
            return
        except OSError as error:
            if error.errno != errno.EADDRINUSE:
                raise
            if time.monotonic() >= deadline:
                raise TimeoutError(f'The previous server did not release port {port} within ten seconds.') from error
            time.sleep(0.1)


def stop(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    if os.name == 'nt':
        subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    else:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            return
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        if os.name == 'nt':
            process.kill()
        else:
            os.killpg(process.pid, signal.SIGKILL)
        process.wait()


def run(command: list[str], **options) -> int:
    process = subprocess.Popen(command, cwd=ROOT, start_new_session=os.name != 'nt',
                               creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0)
    try:
        url = options.get('url')
        if url:
            deadline = time.monotonic() + 300
            while process.poll() is None:
                try:
                    with urlopen(url, timeout=1) as response:
                        ready = response.status == 200
                    if ready:
                        print(f'\nThe Broken Atlas is ready: {url}\nPress Ctrl+C to stop.\n', flush=True)
                        if options.get('browser'):
                            try:
                                webbrowser.open(url)
                            except webbrowser.Error:
                                pass  # The printed URL remains usable without a desktop browser.
                        break
                except (OSError, URLError):
                    pass
                if time.monotonic() >= deadline:
                    raise TimeoutError('Startup exceeded five minutes. Check the npm output above and retry.')
                time.sleep(0.2)
        return process.wait()
    finally:
        stop(process)


def port_number(value: str) -> int:
    try:
        port = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError('Port must be an integer from 1 through 65535.') from None
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError('Port must be an integer from 1 through 65535.')
    return port


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1', help='Listen address (default: 127.0.0.1).')
    parser.add_argument('--port', type=port_number, default=5173, help='Fixed local port (default: 5173).')
    parser.add_argument('--no-browser', action='store_true', help='Print the URL without opening a browser.')
    parser.add_argument('--install', action='store_true', help='Reinstall locked npm dependencies before starting.')
    args = parser.parse_args()
    def terminate(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, terminate)
    node, npm = shutil.which('node'), shutil.which('npm')
    if not node or not npm:
        parser.exit(1, 'Install Node.js 20.19+ or 22.12+ with npm, then run this script again.\n')
    try:
        check_node(node)
        restart_existing_server(args.host, args.port)
        if args.install or not dependencies_ready(ROOT):
            print('Installing locked dependencies with npm ci…', flush=True)
            result = run([npm, 'ci'])
            if result:
                return result
        host = {'0.0.0.0': '127.0.0.1', '::': '::1'}.get(args.host, args.host)
        if ":" in host:
            host = f'[{host}]'
        url = f'http://{host}:{args.port}/'
        print('Preparing the browser Python runtime and starting the course…', flush=True)
        return run([npm, 'run', 'dev', '--', '--host', args.host, '--port', str(args.port), '--strictPort'],
                   url=url, browser=not args.no_browser)
    except KeyboardInterrupt:
        print('\nThe Broken Atlas stopped.', flush=True)
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f'Could not start The Broken Atlas: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
