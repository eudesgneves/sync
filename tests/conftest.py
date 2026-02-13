"""Pytest fixtures compartilhadas."""

import os

import pytest


@pytest.fixture(scope="session")
def env_vars():
    """Garante que testes não dependam de .env real."""
    return {
        "BLING_CLIENT_ID": "test_client",
        "BLING_CLIENT_SECRET": "test_secret",
        "BLING_ACCESS_TOKEN": "test_token",
        "MYSQL_HOST": "localhost",
        "MYSQL_DATABASE": "bling_sync_test",
    }


@pytest.fixture(autouse=True)
def mock_env(monkeypatch, env_vars):
    for k, v in env_vars.items():
        monkeypatch.setenv(k, v, prepend=False)
