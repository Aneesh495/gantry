"""Smoke-test the installed Python SDK with an explicitly paired native library."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
library = Path(sys.argv[1]).resolve(strict=True)

with tempfile.TemporaryDirectory(prefix="gantry installed sdk ") as directory:
    stage = Path(directory)
    wheels = stage / "wheels"
    source = stage / "source"
    shutil.copytree(root / "bindings/python", source, ignore=shutil.ignore_patterns("build", "*.egg-info", "__pycache__"))
    pip = [sys.executable, "-m", "pip", "--disable-pip-version-check"]
    subprocess.run([*pip, "wheel", "--no-index", "--no-build-isolation", "--no-deps",
                    "--wheel-dir", wheels, source], cwd=stage, check=True)
    wheel, = wheels.glob("pygantry-*.whl")
    target = stage / "installed"
    subprocess.run([*pip, "install", "--no-index", "--no-deps", "--target", target, wheel],
                   cwd=stage, check=True)
    native = stage / "paired native"
    native.mkdir()
    shutil.copyfile(library, native / library.name)
    env = {**os.environ, "PYTHONPATH": str(target), "GANTRY_LIBRARY": str(native / library.name)}
    probe = """
import os
from pathlib import Path
import pygantry
from pygantry._native import get_lib

assert Path(pygantry.__file__).resolve().is_relative_to(Path(os.environ["PYTHONPATH"]).resolve())
assert Path(get_lib()._name).resolve() == Path(os.environ["GANTRY_LIBRARY"]).resolve()
"""
    subprocess.run([sys.executable, "-c", probe], cwd=stage, env=env, check=True)
    env["GANTRY_LIBRARY"] = str(native / "missing-library")
    missing = subprocess.run([sys.executable, "-c", probe], cwd=stage, env=env,
                             capture_output=True, text=True)
    assert missing.returncode != 0 and "GANTRY_LIBRARY does not name a file" in missing.stderr, missing.stderr
print("Installed SDK loaded only its explicitly paired native library.")
