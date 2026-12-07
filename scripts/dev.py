"""Launch the local PHEROMONE API and website; Ctrl+C stops only owned processes."""
from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--api-port', type=int, default=8000)
    parser.add_argument('--web-port', type=int, default=5173)
    args = parser.parse_args()
    if args.api_port == args.web_port or not all(1 <= p <= 65535 for p in [args.api_port, args.web_port]):
        parser.error('Choose two different ports between 1 and 65535.')
    npm = shutil.which('npm.cmd' if sys.platform == 'win32' else 'npm')
    if not npm or not (ROOT/'web'/'node_modules').is_dir() or importlib.util.find_spec('uvicorn') is None:
        print('Install the Python and web dependencies in README.md first.', file=sys.stderr)
        return 1
    for port in [args.api_port, args.web_port]:
        with socket.socket() as sock:
            try:
                sock.bind(('127.0.0.1',port))
            except OSError:
                print(f'Port {port} is occupied. Choose --api-port and --web-port or stop your existing local server.',file=sys.stderr)
                return 1
    processes: list[subprocess.Popen] = []
    flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
    try:
        api = subprocess.Popen([sys.executable,'-m','uvicorn','api.main:app','--host','127.0.0.1','--port',str(args.api_port)],cwd=ROOT,creationflags=flags)
        processes.append(api)
        import os
        env = os.environ.copy()
        env['VITE_API_BASE_URL'] = f'http://127.0.0.1:{args.api_port}'
        web = subprocess.Popen([npm,'run','dev','--','--host','127.0.0.1','--port',str(args.web_port),'--strictPort'],cwd=ROOT/'web',env=env,creationflags=flags)
        processes.append(web)
        for label,url in [('API',f'http://127.0.0.1:{args.api_port}/health'),('website',f'http://127.0.0.1:{args.web_port}/')]:
            deadline = time.monotonic()+30
            while True:
                if any(p.poll() is not None for p in processes):
                    raise RuntimeError('A local server exited; inspect its output above.')
                try:
                    with urllib.request.urlopen(url, timeout=1) as response:
                        if response.status == 200:
                            break
                except (urllib.error.URLError, TimeoutError):
                    if time.monotonic() >= deadline:
                        raise RuntimeError(f'Timed out waiting for {label}.')
                    time.sleep(.2)
        print(f'\nPHEROMONE ready: http://127.0.0.1:{args.web_port}/\nPress Ctrl+C to stop both local servers.\n',flush=True)
        while all(p.poll() is None for p in processes):
            time.sleep(.25)
        return 1
    except KeyboardInterrupt:
        return 0
    except RuntimeError as error:
        print(error,file=sys.stderr)
        return 1
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                if sys.platform == 'win32':
                    subprocess.run(['taskkill','/F','/T','/PID',str(process.pid)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                else:
                    process.terminate()
        for process in processes:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == '__main__':
    raise SystemExit(main())
