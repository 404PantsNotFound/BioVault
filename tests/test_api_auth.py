"""API tests for the enroll and authenticate flow."""

import logging

import pytest

from backend.api import create_app
from backend.blockchain.connector import BlockchainConnector, ContractConfig


@pytest.fixture
def app(monkeypatch):
    app = create_app()
    # The mock camera rejects about 5% of scans at random, so fix its answer here
    monkeypatch.setattr(app.sensor_manager.get_liveness_sensor(),
                        "_perform_liveness_detection", lambda frame: (True, 0.98))
    app.sensor_manager.get_fingerprint_sensor().config.repeat = True
    yield app
    app.sensor_manager.get_fingerprint_sensor().config.repeat = False


def test_enrolled_user_can_authenticate(app):
    client = app.test_client()
    assert client.post("/api/auth/enroll", json={"user_id": "nik"}).status_code == 201

    response = client.post("/api/auth/authenticate", json={"user_id": "nik"})
    assert response.status_code == 200
    assert response.json["authenticated"] is True


def test_different_finger_is_rejected(app):
    client = app.test_client()
    client.post("/api/auth/enroll", json={"user_id": "nik"})
    app.sensor_manager.get_fingerprint_sensor().config.repeat = False

    response = client.post("/api/auth/authenticate", json={"user_id": "nik"})
    assert response.status_code == 401
    assert response.json["authenticated"] is False


def test_unknown_user_is_rejected(app):
    response = app.test_client().post("/api/auth/authenticate", json={"user_id": "nobody"})
    assert response.status_code == 401


def test_rpc_api_key_is_not_logged(caplog):
    caplog.set_level(logging.DEBUG, logger="backend")
    BlockchainConnector(ContractConfig(
        rpc_url="http://127.0.0.1:1/v3/example-api-key",
        contract_address="0x" + "0" * 40,
        private_key="",
    ))
    assert "127.0.0.1" in caplog.text
    assert "example-api-key" not in caplog.text
