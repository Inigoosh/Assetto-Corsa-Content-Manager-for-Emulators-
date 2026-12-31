"""Detached helper mode for reopening Assetto Corsa Content Manager."""
from __future__ import annotations
import argparse
import ctypes
import os
from pathlib import Path
import subprocess
import sys
import time

def wait_for_process_exit(pid: int) -> bool:
    if os.name != "nt":
        return False
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel32.OpenProcess(0x00100000, False, pid)
    if not handle:
        return False
    try:
        return kernel32.WaitForSingleObject(handle, 0xFFFFFFFF) == 0
    finally:
        kernel32.CloseHandle(handle)

def release_memory() -> None:
    """Hand this waiting helper's memory back to the system while the game runs."""
    if os.name != "nt":
        return
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.SetProcessWorkingSetSize.argtypes = [wintypes.HANDLE, ctypes.c_size_t, ctypes.c_size_t]
    everything = ctypes.c_size_t(-1).value
    kernel32.SetProcessWorkingSetSize(kernel32.GetCurrentProcess(), everything, everything)

def run_game(folder: Path) -> None:
    """Start the game and wait until it closes. Only the game gets the CSP override."""
    env = dict(os.environ)
    if (folder / "dwrite.dll").is_file():
        env["WINEDLLOVERRIDES"] = "dwrite=n,b"
    try:
        game = subprocess.Popen([str(folder / "acs.exe")], cwd=str(folder), env=env)
    except OSError:
        return  # the manager reopens, so the person is not left with nothing
    release_memory()
    game.wait()

def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--manager", required=True)
    parser.add_argument("--game")
    args = parser.parse_args(argv)
    waited = wait_for_process_exit(args.pid)
    if args.game:  # pid is the manager: it may already be gone, which is fine
        time.sleep(0.5)
        run_game(Path(args.game))
    elif not waited:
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
    flags = getattr(subprocess, "DETACHED_PROCESS", 0x8) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)
    try:
        subprocess.Popen(command, cwd=str(manager.parent), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, creationflags=flags)
        return 0
    except Exception:
        return 4
