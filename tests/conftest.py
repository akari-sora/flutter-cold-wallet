"""Shared pytest configuration for the Python host tests."""


def pytest_configure(config):
    # tests/integration/test_h2_nfc_transaction_e2e.py marks its suite with
    # this name; registering it removes pytest's unknown-mark warning and
    # lets `-m host_ffi_integration` select the suite.
    config.addinivalue_line(
        "markers",
        "host_ffi_integration: host test that loads the vault_ffi / wallet_ffi native libraries",
    )
