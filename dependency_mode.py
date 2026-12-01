"""Installation profiles and safe, out-of-process engine transitions."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
READY = ROOT / ".venv" / ".livetranslate-ready"
SETTINGS = ROOT / "user_settings.json"
ENGINES = {"whisper", "funasr", "anime-whisper", "remote-whisper", "crispasr"}


def engine_mode(engine):
    return "crispasr" if engine == "crispasr" else "normal"


def installed_mode():
    try:
        if READY.read_text(encoding="ascii").strip() == "crispasr":
            return "crispasr"
    except (OSError, UnicodeError):
        pass
    # Timestamp markers from earlier releases represent a normal installation.
    return "normal"


def startup_engine():
    if installed_mode() == "crispasr":
        return "crispasr"
    try:
        saved = json.loads(SETTINGS.read_text(encoding="utf-8"))
        if isinstance(saved, dict) and saved.get("asr_engine"):
            return saved["asr_engine"]
    except (OSError, ValueError):
        pass
    import yaml
    with (ROOT / "config.yaml").open(encoding="utf-8") as stream:
        return (yaml.safe_load(stream).get("asr") or {}).get("asr_engine", "funasr")


def launch_mode_switch(engine):
    if engine not in ENGINES:
        raise ValueError("Unknown ASR engine")
    if os.name != "nt":
        raise OSError("The dependency installer is supported on Windows only.")
    # Use a separate console and wait for the entire GUI process to exit before
    # installing; Windows cannot replace DLLs loaded by the running application.
    return subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), str(os.getpid()), engine],
        cwd=ROOT, creationflags=subprocess.CREATE_NEW_CONSOLE,
    )


def wait_for_parent(pid):
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    if not handle:
        if ctypes.get_last_error() == 87:  # Process already exited.
            return
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if kernel.WaitForSingleObject(handle, 0xFFFFFFFF) != 0:
            raise OSError("Could not wait for LiveTranslate to exit.")
    finally:
        kernel.CloseHandle(handle)


def install_and_switch(engine):
    if engine not in ENGINES:
        raise ValueError("Unknown ASR engine")
    mode = engine_mode(engine)
    # Read settings before installation; never change the engine on failure.
    settings = json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}
    if not isinstance(settings, dict):
        raise ValueError("Invalid user settings")
    result = subprocess.run([
        "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
        str(ROOT / "install.ps1"), "-Mode", mode, "-NoPause",
    ], cwd=ROOT)
    if result.returncode != 0 or not READY.is_file() or installed_mode() != mode:
        raise RuntimeError("Installation failed. The previous engine setting was kept. Run install.bat to repair the environment.")
    settings["asr_engine"] = engine
    temporary = SETTINGS.with_suffix(".tmp")
    temporary.write_text(json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(SETTINGS)
    # Keep the new console for normal application logs.
    return subprocess.call([sys.executable, str(ROOT / "main.py")], cwd=ROOT)


if __name__ == "__main__":
    try:
        wait_for_parent(int(sys.argv[1]))
        sys.exit(install_and_switch(sys.argv[2]))
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        input("Press Enter to exit...")
        sys.exit(1)
