# NightShade

NightShade is a Windows display enhancement utility with per-monitor adjustments, LL Sight and Shadow Controls, saved configurations, and global shortcuts.

## Build on Windows

1. Install 64-bit Python for Windows and add it to PATH.
2. Extract this ZIP, then open the NightShade folder that contains build_exe.bat.
3. Double-click build_exe.bat, or run it from Command Prompt:

    build_exe.bat

The first build needs internet access for PySide6 and PyInstaller. When the standalone build succeeds, open dist\NightSight.exe. That EXE can run on its own. If the batch builds NightSight Launcher.exe instead, the standalone build did not complete.

Keep Python environments and local settings out of source ZIPs. The build script creates a fresh environment on each machine.
