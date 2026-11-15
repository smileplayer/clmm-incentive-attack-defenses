import importlib

import pytest


@pytest.mark.parametrize("goi", ["engine", "agents", "metrics", "scenarios", "defenses"])
def test_import_goi(goi):
    importlib.import_module(goi)
