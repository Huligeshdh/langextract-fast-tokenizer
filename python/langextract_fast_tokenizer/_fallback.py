"""The native extension is absent, so the package falls back to pure Python.

Building it needs a Rust toolchain:

    pip install maturin
    maturin develop --release
"""

from ._scan import scan

NATIVE = False
