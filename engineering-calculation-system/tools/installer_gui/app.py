"""Entry point for the Engineering Calculation System deployment console.

Run with:

    python engineering-calculation-system/tools/installer_gui/app.py
    python -m installer_gui.app

The UI implementation lives in qt_app.py so this wrapper can check the Qt
dependency before importing PySide6-heavy modules.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def _ensure_package_importable() -> None:
    """Allow direct execution from tools/installer_gui/app.py."""

    if __package__:
        return
    tools_dir = Path(__file__).resolve().parents[1]
    tools_dir_str = str(tools_dir)
    if tools_dir_str not in sys.path:
        sys.path.insert(0, tools_dir_str)


def _ensure_pyside6() -> None:
    try:
        from PySide6 import QtWidgets  # noqa: F401
        return
    except ImportError as error:
        if getattr(sys, "frozen", False):
            raise RuntimeError("The bundled Qt runtime could not load. Verify the installer checksum and run a fresh copy.") from error
        if not isinstance(error, ModuleNotFoundError) or error.name != "PySide6":
            raise SystemExit(f"The installed PySide6 runtime could not load: {error}") from error

    notice = "The source deployment console requires PySide6. Run `python -m pip install PySide6` and try again."
    if sys.stdin is None or not sys.stdin.isatty():
        raise SystemExit(notice)
    print(notice)
    try:
        answer = input("Install PySide6 into the active Python environment now? [y/N] ").strip().lower()
    except EOFError:
        raise SystemExit(notice) from None
    if answer not in ("y", "yes"):
        raise SystemExit(1)
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "PySide6"], check=True)
        from PySide6 import QtWidgets  # noqa: F401
    except (OSError, subprocess.CalledProcessError, ImportError) as error:
        raise SystemExit(f"Could not start the deployment console after installing PySide6: {error}") from error


def main(argv: list[str] | None = None) -> int:
    _ensure_package_importable()
    args = list(sys.argv[1:] if argv is None else argv)
    if "--self-test-runtime" in args:
        from installer_gui.service import runtime_self_test
        index = args.index("--self-test-runtime")
        if index + 1 >= len(args):
            raise SystemExit("--self-test-runtime requires an empty sandbox path")
        runtime_self_test(Path(args[index + 1]))
        return 0
    _ensure_pyside6()

    if __package__:
        from .qt_app import main as qt_main
    else:
        from installer_gui.qt_app import main as qt_main

    return qt_main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
