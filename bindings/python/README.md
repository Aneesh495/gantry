# pygantry

Python bindings for the Gantry C library. The Python wheel does not include the
native library. Build the library with `make lib` from the same Gantry revision
as the wheel, and set `GANTRY_LIBRARY` to the absolute path of that library
(`build/libgantry.so` on Linux, `build/libgantry.dylib` on macOS). If an explicit
path is set but is unusable, the SDK fails rather than loading a different copy.

To exercise a clean local wheel installation and library load, install
`setuptools` and `wheel` in the selected Python environment and run
`make test-python-installed` from the repository root.
