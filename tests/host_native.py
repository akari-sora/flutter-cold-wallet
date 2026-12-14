"""Locate host-built native artifacts for the Python host tests.

Cargo names its outputs after the host platform: the ``vault_ffi`` crate
builds ``vault_ffi.dll`` on Windows, ``libvault_ffi.dylib`` on macOS and
``libvault_ffi.so`` on Linux, and executables carry ``.exe`` only on
Windows. The suites used to hard-code the Windows names, so on macOS and
Linux they skipped or failed although the libraries were built. Every
suite now asks this module for the path instead.

Nothing here builds, downloads or executes anything; it only computes
paths. Whether a missing artifact skips or fails a test stays the decision
of the suite that needs it.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Sequence

REPO_ROOT = Path(__file__).resolve().parent.parent


def library_filename(crate: str, platform: str | None = None) -> str:
    """File name Cargo gives the cdylib of ``crate`` on ``platform``."""
    platform = sys.platform if platform is None else platform
    if platform == "win32":
        return f"{crate}.dll"
    if platform == "darwin":
        return f"lib{crate}.dylib"
    return f"lib{crate}.so"


def executable_filename(name: str, platform: str | None = None) -> str:
    """File name of the executable ``name`` on ``platform``."""
    platform = sys.platform if platform is None else platform
    return f"{name}.exe" if platform == "win32" else name


def native_library(crate: str, profiles: Sequence[str] = ("debug",)) -> Path:
    """Path of the host library of ``crate`` (``vault_ffi`` or ``wallet_ffi``).

    ``VAULT_FFI_PATH`` / ``WALLET_FFI_PATH`` win when set, as the README
    documents for the Flutter tests. Otherwise the first existing
    ``target/<profile>/<file>`` is returned, and when none exists the path
    of the first profile, so the caller can name it in its message.
    """
    override = os.environ.get(crate.upper() + "_PATH")
    if override:
        return Path(override)
    candidates = [REPO_ROOT / "target" / profile / library_filename(crate) for profile in profiles]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


FIXTURE_SYMBOL = {"vault_ffi": "vault_load_test_mnemonic"}


def fixture_library(crate: str) -> Path:
    """Path of the host library of ``crate`` built with ``--features test-fixtures``.

    The older host-FFI suites (G3, G4, G6, G7, H2) drive the Vault through
    test-only exports such as ``vault_load_test_mnemonic``. The production
    build does not export them, on purpose, so these suites need their own
    build::

        cargo build --locked -p wallet_ffi -p vault_ffi --features test-fixtures \
            --target-dir target/test-fixtures

    ``VAULT_FFI_TEST_FIXTURES_PATH`` / ``WALLET_FFI_TEST_FIXTURES_PATH`` win
    when set. Otherwise ``target/test-fixtures/debug`` is tried first and
    then ``target/debug``, where earlier instructions put the fixture build.
    ``VAULT_FFI_PATH`` / ``WALLET_FFI_PATH`` are deliberately ignored here:
    they name the production libraries.
    """
    override = os.environ.get(crate.upper() + "_TEST_FIXTURES_PATH")
    if override:
        return Path(override)
    name = library_filename(crate)
    candidates = [
        REPO_ROOT / "target" / "test-fixtures" / "debug" / name,
        REPO_ROOT / "target" / "debug" / name,
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def has_test_fixtures(crate: str, lib) -> bool:
    """Whether the loaded ``lib`` of ``crate`` exports its test-only entry points."""
    symbol = FIXTURE_SYMBOL.get(crate)
    return symbol is None or hasattr(lib, symbol)


def reference_oracle_binary() -> Path:
    """Path of the release build of ``tools/reference_oracle``.

    The crate is a workspace member, so ``cargo build --release --locked
    -p reference_oracle`` writes to the workspace ``target/``; a build with
    its own target directory writes under ``tools/reference_oracle/target``.
    Both are accepted. When neither exists the workspace path is returned.
    """
    name = executable_filename("reference_oracle")
    candidates = [
        REPO_ROOT / "target" / "release" / name,
        REPO_ROOT / "tools" / "reference_oracle" / "target" / "release" / name,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]


def bitcoind_default_path() -> Path:
    """Default location of the Bitcoin Core test binary (``BITCOIND_PATH`` overrides it)."""
    return REPO_ROOT / "target" / "test-tools" / "bitcoin-31.1" / "bin" / executable_filename("bitcoind")
