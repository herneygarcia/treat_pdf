import pytest
from fastapi.testclient import TestClient

from treat_pdf.api.app import create_app


@pytest.fixture
def client() -> TestClient:
    # raise_server_exceptions=False: see the real 500 response instead of the exception
    return TestClient(create_app(), raise_server_exceptions=False)
