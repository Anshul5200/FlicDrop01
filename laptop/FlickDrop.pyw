"""Double-click to start FlickDrop without the black console window."""
import os, runpy, sys, traceback

sys.stdout = sys.stdout or open(os.devnull, "w")
sys.stderr = sys.stderr or open(os.devnull, "w")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
try:
    runpy.run_path(os.path.join(here, "flickdrop.py"), run_name="__main__")
except BaseException as e:
    if not (isinstance(e, SystemExit) and e.code in (None, 0)):
        text = str(e) if isinstance(e, SystemExit) else traceback.format_exc()
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, text, "FlickDrop could not start", 0x10)
        else:
            print(text, file=sys.stderr)
