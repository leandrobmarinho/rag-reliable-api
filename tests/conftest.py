import os

import pytest
from fastapi.testclient import TestClient

# Ensure predictable defaults for CI (mock LLM, local data/)
os.environ.setdefault("LLM_PROVIDER", "mock")


@pytest.fixture()
def client() -> TestClient:
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
