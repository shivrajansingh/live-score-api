import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import create_app  # noqa: E402


def build_app(**overrides):
    config = {
        "TESTING": True,
        "UPSTREAM_URL": "",
        "UPSTREAM_TOKEN": "",
        "UPSTREAM_TIMEOUT": 8.0,
        "CORS_ALLOWED_ORIGINS": ["*"],
        "DEBUG": False,
    }
    config.update(overrides)
    return create_app(config)


@pytest.fixture
def app():
    return build_app()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def runner_app():
    return build_app
