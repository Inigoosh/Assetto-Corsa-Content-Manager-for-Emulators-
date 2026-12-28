"""Detached Windows helper: wait for the launched Assetto Corsa process to exit."""
from __future__ import annotations

import argparse
import ctypes
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Sequence


def wait_for_process_exit(pid: int) -> bool:
    """Wait until the specified Windows process exits."""
    if os.name != "nt":
        return False

    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = [
        wintypes.DWORD, wintypes.BOOL, wintypes.DWORD
    ]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.WaitForSingleObject.argtypes = [
        wintypes.HANDLE, wintypes.DWORD
    ]
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    handle = kernel32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    if not handle:
        return False

    try:
        return kernel32.WaitForSingleObject(handle, 0xFFFFFFFF) == 0
    finally:
        kernel32.CloseHandle(handle)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Reopen Assetto Corsa Content Manager after Assetto Corsa exits."
    )
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--manager", required=True)
    args = parser.parse_args(argv)

    if not wait_for_process_exit(args.pid):
        return 2

    time.sleep(1.5)

    manager = Path(args.manager).resolve()
    if not manager.is_file():
        return 3

    if manager.suffix.lower() == ".py":
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        runner = str(pythonw if pythonw.exists() else Path(sys.executable))
        command = [runner, str(manager)]
    else:
        command = [str(manager)]

    flags = (
        getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
        | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
    )

    try:
        subprocess.Popen(
            command,
            cwd=str(manager.parent),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            creationflags=flags,
        )
        return 0
    except Exception:
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
