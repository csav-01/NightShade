# NightShade

<img src="NightSight.png" alt="NightShade owl logo" width="88" height="88">

NightShade is a Windows utility for tuning visibility in low-light scenes. It gives you separate controls for dark detail, washed-out midtones, and bright highlights on the display you choose.

## What you can do

- **Tune each display.** Adjust gamma, brightness, contrast, shadows, and tint.
- **Use LL Sight.** Try the cool-toned LL Scope preset, or apply Shadow Controls on their own or over a base effect. Adjust shadow lift, haze reduction, and lamp glare independently.
- **Switch configurations.** Save Enhancement profiles and cycle through them with customizable global shortcuts. The next and previous shortcuts support keyboard combinations and mouse side buttons.
- **Restore your display.** Turn off the current adjustment or use **Restore all displays** to return adjusted monitors to their original color response.

## Run a standalone build

If you received a standalone `NightSight.exe`, double-click it to open NightShade. If it came in a ZIP, extract it first. The standalone EXE includes Python and Qt.

## Build from source

You’ll need 64-bit Python for Windows on your `PATH` and internet access for the first build. Clone this repository or use **Code → Download ZIP** and extract it into a fresh folder.

Open Command Prompt in the folder containing `build_exe.bat`, then run:

```cmd
build_exe.bat
```

The script sets up a local Python environment, installs PySide6 and PyInstaller, and creates `dist\NightSight.exe`. This is the file to share with testers. If the script produces `NightSight Launcher.exe`, that launcher uses the source folder and its local `.venv`.

## Quick start

1. Pick your monitor in the display toolbar.
2. Open **Enhancement** to tune the base picture, or **LL Sight** to adjust the scope preset and shadow layer.
3. Enable the effect and adjust it while comparing the same dark scene and bright highlights.
4. Use **Profiles** to save your Enhancement settings. Under **Hotkeys → Record shortcuts**, assign next and previous configuration shortcuts. They start unassigned.
5. Use **Test hotkeys** to verify shortcuts in your setup without changing the display.

## Troubleshooting

| Issue | What to check |
| --- | --- |
| Python points to a path on another PC | Extract the source into a fresh folder. If a copied `.venv` is present, the build script moves an unusable environment aside and creates a fresh one. |
| The display adjustment looks unchanged | Confirm the correct display is selected and the effect is enabled. Check **Diagnostics** for driver feedback. |
| A global shortcut does not fire | Try **Test hotkeys**, check for conflicts, and try the **Key-state polling** backend if Standard registration fails. |

NightShade uses Windows display color curves. SDR is recommended. It can bring out detail already present in dark tones, while pixels rendered completely black remain black.

## Development

After the batch file sets up dependencies, run the source app or test the GUI and shortcut logic from Command Prompt:

```cmd
".venv\Scripts\python.exe" qml_main.py
".venv\Scripts\python.exe" -m unittest test_qml_interactions test_polling_hotkeys
```
