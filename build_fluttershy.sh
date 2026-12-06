#!/usr/bin/env bash
# Build the standalone FlutterShy fin-flutter GUI as a single Linux executable.
#
# Requirements:
#   - Python 3 with PyInstaller and the project's runtime packages
#   - LIEF is only needed when the host lacks binutils (objdump/objcopy)
#
# Usage:
#   ./build_fluttershy.sh
#   FLUTTERSHY_CONSOLE=1 ./build_fluttershy.sh   # keep a console for diagnostics
#
# Output:
#   dist/FlutterShy

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if [ -z "${PYTHON:-}" ]; then
    if [ -x "$HOME/.cache/RamSTARS/venv313/bin/python" ]; then
        PYTHON="$HOME/.cache/RamSTARS/venv313/bin/python"
    elif command -v python3.13 >/dev/null 2>&1; then
        PYTHON="$(command -v python3.13)"
    else
        PYTHON="python3"
    fi
fi

SHIM_DIR="$(mktemp -d)"
cleanup() {
    rm -rf "$SHIM_DIR"
}
trap cleanup EXIT

# PyInstaller's Linux bootloader injects its archive using objcopy.  The
# Freedesktop SDK runtime does not ship binutils, so use small shims when the
# real tools are unavailable.
if ! command -v objdump >/dev/null 2>&1; then
    cat > "$SHIM_DIR/objdump" <<'SH'
#!/bin/sh
exit 0
SH
    chmod +x "$SHIM_DIR/objdump"
fi

if ! command -v objcopy >/dev/null 2>&1; then
    cat > "$SHIM_DIR/objcopy" <<'PY'
#!/usr/bin/env python3
"""PyInstaller-compatible objcopy shim backed by LIEF."""
import os
import sys

try:
    import lief
except ImportError:
    raise SystemExit(
        "objcopy is unavailable and LIEF is not installed; "
        "install binutils or run: python3 -m pip install --user lief"
    )


def add_section(spec, target):
    if "=" not in spec:
        raise SystemExit(f"bad --add-section argument: {spec}")
    name, source = spec.split("=", 1)
    data = open(source, "rb").read()
    binary = lief.parse(target)
    if binary is None:
        raise SystemExit(f"could not parse {target}")
    for section in list(binary.sections):
        if section.name == name:
            binary.remove_section(section)
    section = lief.ELF.Section(name)
    section.content = list(data)
    section.type = lief.ELF.Section.TYPE.PROGBITS
    section.flags = lief.ELF.Section.FLAGS.ALLOC
    binary.add(section, loaded=False)
    binary.write(target)
    os.chmod(target, os.stat(target).st_mode | 0o111)


args = sys.argv[1:]
if "--add-section" in args:
    index = args.index("--add-section")
    if index + 2 >= len(args):
        raise SystemExit("missing --add-section operands")
    add_section(args[index + 1], args[index + 2])
PY
    chmod +x "$SHIM_DIR/objcopy"
fi

export PATH="$SHIM_DIR:$PATH"
export PYTHONPATH="$ROOT/core:$ROOT/scripts${PYTHONPATH:+:$PYTHONPATH}"

"$PYTHON" -m PyInstaller --noconfirm --clean "$ROOT/FlutterShy.spec"

echo
echo "Built: $ROOT/dist/FlutterShy"
echo "Size:  $(du -h "$ROOT/dist/FlutterShy" | cut -f1)"
