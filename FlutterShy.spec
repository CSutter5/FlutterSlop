# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build for the standalone FlutterShy fin-flutter GUI.

Build (Linux):
    ./build_fluttershy.sh

Build (Windows):
    python -m PyInstaller --noconfirm --clean FlutterShy.spec

The output is a single executable at ``dist/FlutterShy`` (Linux) or
``dist/FlutterShy.exe`` (Windows).
"""

from pathlib import Path
import os

ROOT = Path(SPECPATH).resolve()

hiddenimports = [
    # The FlutterShy port and its adapter.
    "fluttershy_python",
    "fluttershy_python.atmos",
    "fluttershy_python.calculate_fin_properties",
    "fluttershy_python.kearns_supersonic",
    "fluttershy_python.tr496_tr685",
    "fluttershy_python.flutter_shy",
    "fluttershy_python.ork_import",
    "flutter_adapter",
    "fin_frequencies",
    # Matplotlib's Qt canvas backend.
    "matplotlib.backends.backend_qtagg",
]

datas = []

# Under Windows, PyInstaller's Qt hook does not reliably discover the wheel's
# platform plugins.  Add them explicitly so the .exe can create a Qt window.
qt_binaries = []
if os.name == "nt":
    try:
        import PyQt6
        qt_root = Path(PyQt6.__file__).resolve().parent / "Qt6"
    except Exception:
        qt_root = None
    if qt_root is not None and qt_root.is_dir():
        for plugin in (
            "platforms", "styles", "imageformats", "iconengines",
            "tls", "networkinformation", "generic",
        ):
            source = qt_root / "plugins" / plugin
            if source.is_dir():
                datas.append((
                    str(source), f"PyQt6/Qt6/plugins/{plugin}"
                ))
        resources = qt_root / "resources"
        if resources.is_dir():
            datas.append((str(resources), "PyQt6/Qt6/resources"))

a = Analysis(
    [str(ROOT / "core" / "fluttershy_python" / "flutter_shy_gui.py")],
    pathex=[
        str(ROOT / "core"),
    ],
    binaries=qt_binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "rocketpy",
        "PyQt5",
        "PySide2",
        "PySide6",
        "tkinter",
        # Large optional packages pulled in by scipy/matplotlib discovery.
        # FlutterShy only needs numpy, scipy.special, scipy.optimize,
        # matplotlib's QtAgg backend, and PyQt6.
        "pandas",
        "numba",
        "llvmlite",
        "Cython",
        "pyximport",
        "IPython",
        "jupyter",
        "notebook",
        "pytest",
        "sphinx",
        "setuptools",
        "pkg_resources",
        "gi",
        "Gtk",
        "gtk",
        "wx",
    ],
    noarchive=False,
    optimize=0,
)

# The build host can expose host-provided BLAS/runtime libraries through
# /lib64 even though they are not valid dependencies of the frozen scipy
# wheels.  Keep scipy's own scipy.libs copies and drop the host-only copies.
_DROP_BINARIES = {
    "libflexiblas.so.3",
    "libgfortran.so.5",
    "libquadmath.so.0",
    "libasound.so.2",
    "libglib-2.0.so.0",
    "liblcms2.so.2",
    "libmvec.so.1",
    "libopus.so.0",
    "libpixman-1.so.0",
    "libsqlite3.so.0",
    "libvorbis.so.0",
}
a.binaries = [
    entry for entry in a.binaries
    if Path(entry[0]).name not in _DROP_BINARIES
]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="FlutterShy",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
