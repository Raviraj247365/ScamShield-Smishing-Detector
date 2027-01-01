
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from src.api import app


def test_health_and_predict(small_bundle):
    with TestClient(app) as c:
        health = c.get("/health").json()
        assert health["status"] == "ok"
        assert health["model_loaded"] is True

        r = c.post(
            "/predict",
            json={"text": "Update KYC now http://sbi-kyc-update.xyz"},
        )

        assert r.status_code == 200
        assert r.json()["label"] == "SCAM"


def test_validation(small_bundle):
    with TestClient(app) as c:
        assert c.post("/predict", json={"text": ""}).status_code == 422

        assert c.post(
            "/predict",
            json={"text": "A" * 1001},
        ).status_code == 422

        assert c.post(
            "/predict/batch",
            json={"messages": []},
        ).status_code == 422

        assert c.post(
            "/predict/batch",
            json={"messages": ["hi", "bit.ly/x KYC blocked"]},
        ).status_code == 200


def test_batch_rejects_oversized_message(small_bundle):
    with TestClient(app) as c:
        response = c.post(
            "/predict/batch",
            json={"messages": ["Normal message", "A" * 1001]},
        )

        assert response.status_code == 422


def test_batch_rejects_empty_message(small_bundle):
    with TestClient(app) as c:
        response = c.post(
            "/predict/batch",
            json={"messages": ["Normal message", ""]},
        )

        assert response.status_code == 422


def test_batch_rejects_more_than_100_messages(small_bundle):
    with TestClient(app) as c:
        response = c.post(
            "/predict/batch",
            json={"messages": ["hello"] * 101},
        )

        assert response.status_code == 422



def test_openapi_documents_response_models():
    schema = app.openapi()

    assert schema["info"]["version"] == "1.2.0"
    assert schema["paths"]["/predict"]["post"]["responses"]["200"][
        "content"
    ]["application/json"]["schema"]["$ref"].endswith("/PredictionResponse")

    assert schema["paths"]["/health"]["get"]["responses"]["200"][
        "content"
    ]["application/json"]["schema"]["$ref"].endswith("/HealthResponse")



def test_openapi_documents_batch_response_model():
    schema = app.openapi()
    response_schema = schema["paths"]["/predict/batch"]["post"]["responses"]["200"][
        "content"
    ]["application/json"]["schema"]

    assert response_schema["$ref"].endswith("/BatchResponse")
    assert "BatchResponse" in schema["components"]["schemas"]

def test_frontend_cors_preflight():
    with TestClient(app) as c:
        response = c.options(
            "/predict",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )

        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == (
            "http://localhost:5173"
        )
