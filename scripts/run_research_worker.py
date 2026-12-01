"""Isolated worker for the imported team's models (launched by the main API)."""
import argparse
import os
import sys
import threading
import time
from pathlib import Path

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--parent-pid', type=int)
    args = parser.parse_args()
    if args.parent_pid:
        def watch_parent():
            if os.name == 'nt':
                import ctypes
                kernel = ctypes.WinDLL('kernel32', use_last_error=True)
                kernel.OpenProcess.restype = ctypes.c_void_p
                kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
                kernel.CloseHandle.argtypes = [ctypes.c_void_p]
                handle = kernel.OpenProcess(0x00100000, False, args.parent_pid)
                if handle:
                    kernel.WaitForSingleObject(handle, 0xffffffff)
                    kernel.CloseHandle(handle)
                os._exit(0)
            else:
                while os.getppid() == args.parent_pid:
                    time.sleep(1)
                os._exit(0)
        threading.Thread(target=watch_parent, daemon=True).start()
    folder = Path(__file__).resolve().parents[1] / 'research model'
    sys.path.insert(0, str(folder))
    os.chdir(folder)
    import uvicorn
    uvicorn.run('app:app', host='127.0.0.1', port=args.port, access_log=False)
