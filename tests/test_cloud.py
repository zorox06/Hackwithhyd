"""Exercise separate Vercel requests against an in-memory Hindsight stand-in."""

import hashlib
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import band_agent, cloud, main, memory


@pytest.fixture
def server(monkeypatch):
    docs = []
    monkeypatch.setenv("SESSION_SIGNING_KEY", "test-signing-key")
    monkeypatch.setenv("BAND_WAKE_SECRET", "test-wake")
    monkeypatch.setenv("HINDSIGHT_API_URL", "https://test.invalid")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    cloud._limits.clear()

    class Remote:
        def close(self):
            pass

        def list_documents(self, **kwargs):
            assert kwargs["tags_match"] == "all_strict"
            # Include foreign documents to exercise local filtering.
            return SimpleNamespace(items=docs)

        def retain(self, document_id, metadata, tags, **kwargs):
            docs.append(
                SimpleNamespace(id=document_id, document_metadata=metadata, tags=tags)
            )
            return SimpleNamespace(success=True)

        def recall(self, tags, **kwargs):
            rows = [r["id"] for r in memory.examples()]
            rows += [doc.id for doc in docs if set(doc.tags).intersection(tags)]
            return SimpleNamespace(
                results=[SimpleNamespace(document_id=x) for x in rows]
            )

        def reflect(self, **kwargs):
            assert kwargs["tags"] == [docs[0].tags[0]]
            assert kwargs["tags_match"] == "all_strict"
            return SimpleNamespace(text="Reviewed GOV-301.")

    monkeypatch.setattr(memory, "client", Remote)
    app = FastAPI()
    cloud.install(app)
    app.get("/queue")(main.queue)
    app.get("/items/{ticket}")(main.detail)
    app.post("/items/{ticket}/decision")(main.decide)
    app.post("/audit/brief")(main.audit)
    return app


def test_isolated_hosted_reviews(server):
    first = TestClient(server, base_url="https://testserver")
    other = TestClient(server, base_url="https://testserver")
    response = first.get("/items/GOV-301")
    assert "secure" in response.headers["set-cookie"].lower()
    assert "no-store" in response.headers["cache-control"]
    body = {"action": "Approve", "version": response.json()["version"]}
    url = "/items/GOV-301/decision"
    assert other.post(url, json=body).status_code == 409
    assert (
        first.post(url, json=dict(body, version=body["version"] + "x")).status_code
        == 409
    )
    assert (
        first.post(url, json=body, headers={"Sec-Fetch-Site": "cross-site"}).status_code
        == 403
    )
    assert first.post(url, json=body).json()["status"] == "Hindsight"
    assert first.post(url, json=body).status_code == 409
    again = TestClient(server, base_url="https://testserver")
    again.cookies.update(first.cookies)
    assert again.get("/queue").json()["memories"] == 13
    assert other.get("/queue").json()["memories"] == 12
    assert (
        again.get("/items/GOV-313").json()["on"]["memory_citations"][0]["id"]
        == "GOV-301"
    )
    assert (
        again.post("/audit/brief").json()["source"] == "Ledger + Hindsight reflection"
    )
    assert other.post("/audit/brief").json()["records"] == []


def test_band_wake_only_uses_trusted_channel(server, monkeypatch):
    wake = AsyncMock(return_value={"replied": True})
    monkeypatch.setattr(band_agent, "wake_once", wake)
    c = TestClient(server)
    assert c.post("/band/wake/bad").status_code == 404
    wake.assert_not_awaited()
    key = hashlib.sha256(b"test-wake").hexdigest()
    assert c.post("/band/wake/" + key, json={"message": "untrusted"}).json() == {
        "replied": True
    }
    wake.assert_awaited_once_with()


def test_missing_key_stops_cloud_access(server, monkeypatch):
    monkeypatch.delenv("SESSION_SIGNING_KEY")
    assert TestClient(server).get("/queue").status_code == 503
