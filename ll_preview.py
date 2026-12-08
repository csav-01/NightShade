"""Run the experimental LL Sight window-capture preview."""
import argparse
from pathlib import Path
import subprocess
import sys

import PySide6
from PySide6.QtCore import QObject, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtMultimedia import QMediaCaptureSession, QScreenCapture, QVideoSink, QWindowCapture
from PySide6.QtQml import QQmlApplicationEngine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window", default="Star Citizen", help="Exact title of the window to capture")
    parser.add_argument("--display", type=int, help="Capture a display by its 1-based Qt index")
    args = parser.parse_args()

    source = Path(__file__).with_name("ll_preview.frag")
    shader = source.with_suffix(".qsb")
    if not shader.exists() or shader.stat().st_mtime_ns < source.stat().st_mtime_ns:
        compiler = Path(PySide6.__file__).with_name("qsb.exe")
        subprocess.run([str(compiler), "--hlsl", "50", "-o", str(shader), str(source)], check=True)

    app = QGuiApplication(sys.argv[:1])
    session = QMediaCaptureSession()
    preview_screen = None
    if args.display is None:
        matches = [window for window in QWindowCapture.capturableWindows()
                   if window.description().strip().casefold() == args.window.strip().casefold()]
        if len(matches) != 1:
            print(f"Expected one visible window titled {args.window!r}, found {len(matches)}.", file=sys.stderr)
            return 1
        capture = QWindowCapture()
        capture.setWindow(matches[0])
        session.setWindowCapture(capture)
        target = args.window
    else:
        screens = app.screens()
        if len(screens) < 2 or not 1 <= args.display <= len(screens):
            print("Display capture needs a valid display index and a second display for the preview.", file=sys.stderr)
            return 1
        selected = screens[args.display - 1]
        preview_screen = next(screen for screen in screens if screen != selected)
        capture = QScreenCapture()
        capture.setScreen(selected)
        session.setScreenCapture(capture)
        target = selected.name()

    engine = QQmlApplicationEngine()
    engine.load(str(source.with_suffix(".qml")))
    if not engine.rootObjects():
        return 1
    root = engine.rootObjects()[0]
    if preview_screen is not None:
        root.setScreen(preview_screen)
        bounds = preview_screen.availableGeometry()
        root.setX(bounds.x())
        root.setY(bounds.y())
    video = root.findChild(QObject, "captureVideo")
    sink: QVideoSink = video.property("videoSink")
    session.setVideoSink(sink)
    app.aboutToQuit.connect(capture.stop)

    def capture_error(_error, message):
        root.setProperty("status", message)
        print(message, file=sys.stderr)

    capture.errorOccurred.connect(capture_error)
    frames = 0
    reported_first_frame = False

    def frame_received(frame):
        nonlocal frames, reported_first_frame
        if frame.isValid():
            frames += 1
            if not reported_first_frame:
                print(f"Capturing {frame.width()}x{frame.height()} from {target}.", flush=True)
                reported_first_frame = True

    def report_rate():
        nonlocal frames
        if capture.isActive() and reported_first_frame:
            root.setProperty("status", f"{frames} captured frames/s")
        frames = 0

    sink.videoFrameChanged.connect(frame_received)
    timer = QTimer()
    timer.timeout.connect(report_rate)
    timer.start(1000)
    capture.start()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
