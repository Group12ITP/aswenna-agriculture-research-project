"""Child receipt/model worker that exits when its main API process exits."""
import argparse
import os
from pathlib import Path
import sys
import threading
import time

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--service', choices=['bill', 'model'], required=True)
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--parent-pid', type=int, required=True)
    args = parser.parse_args()
    def watch():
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
        while os.getppid() == args.parent_pid:
            time.sleep(1)
        os._exit(0)
    threading.Thread(target=watch, daemon=True).start()
    folder = Path(__file__).resolve().parents[1] / 'Aswanna' / ('bill-service' if args.service == 'bill' else 'so1-service')
    sys.path.insert(0, str(folder))
    os.chdir(folder)
    import uvicorn
    uvicorn.run('main:app' if args.service == 'bill' else 'prediction_api:app', host='127.0.0.1', port=args.port, access_log=False)
