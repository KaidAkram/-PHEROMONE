"""Execute original browser QA logic with isolated ports/output and native Vite config loader.

No assertions or application sources are altered. Build must target API port 8017.
"""
import importlib.util
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('original_browser_qa', ROOT / 'tests/web/e2e_browser_qa.py')
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)
qa.API_PORT = 8017
qa.WEB_PORT = 4173
qa.OUT_DIR = ROOT / 'memory/independent_audit/browser'
qa.SHOTS_DIR = qa.OUT_DIR / 'screenshots'
original_popen = subprocess.Popen

def popen_with_native_loader(args, *a, **kw):
    args = list(args)
    if 'vite' in args and 'preview' in args:
        args.extend(['--configLoader', 'native'])
    return original_popen(args, *a, **kw)

qa.subprocess.Popen = popen_with_native_loader
if __name__ == '__main__':
    raise SystemExit(qa.main())
