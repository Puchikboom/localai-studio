"""Tests for the conversation lifecycle, search, streaming chat and export."""

from __future__ import annotations

from tests.conftest import FailingOllama, FakeOllama, _make_client


def _new_conversation(client, **overrides):
    payload = {"model": "fake:3b-q4_K_M", "title": "Prueba", "system_prompt": "Sé breve."}
    payload.update(overrides)
    return client.post("/api/chats", json=payload)


def test_create_and_list_conversation(client):
    resp = _new_conversation(client)
    assert resp.status_code == 201
    conv = resp.json()
    assert conv["title"] == "Prueba"
    assert conv["model"] == "fake:3b-q4_K_M"
    assert conv["params"]["temperature"] == 0.7

    listing = client.get("/api/chats").json()
    assert len(listing) == 1
    assert listing[0]["id"] == conv["id"]


def test_create_validates_model_required(client):
    assert client.post("/api/chats", json={"model": ""}).status_code == 422


def test_create_validates_params_range(client):
    assert _new_conversation(client, params={"temperature": 9}).status_code == 422


def test_get_update_rename_delete(client):
    conv_id = _new_conversation(client).json()["id"]
    assert client.get(f"/api/chats/{conv_id}").status_code == 200

    patched = client.patch(f"/api/chats/{conv_id}", json={"title": "Renombrada"})
    assert patched.json()["title"] == "Renombrada"

    assert client.delete(f"/api/chats/{conv_id}").status_code == 204
    assert client.get(f"/api/chats/{conv_id}").status_code == 404


def test_search_conversations(client):
    _new_conversation(client, title="Sobre Python")
    _new_conversation(client, title="Sobre Rust")
    hits = client.get("/api/chats", params={"q": "python"}).json()
    assert len(hits) == 1
    assert hits[0]["title"] == "Sobre Python"
    assert client.get("/api/chats", params={"q": "inexistente"}).json() == []


def test_streaming_chat_persists_messages(client):
    conv_id = _new_conversation(client).json()["id"]
    with client.stream("POST", f"/api/chats/{conv_id}/messages", json={"content": "Hola"}) as r:
        assert r.status_code == 200
        text = "".join(r.iter_text())

    assert '"type": "token"' in text
    assert '"type": "done"' in text
    for token in ("Hola", "mundo"):
        assert token in text

    detail = client.get(f"/api/chats/{conv_id}").json()
    roles = [m["role"] for m in detail["messages"]]
    assert roles.count("user") == 1
    assert roles.count("assistant") == 1
    assistant = next(m for m in detail["messages"] if m["role"] == "assistant")
    assert assistant["content"] == "Hola, mundo."
    assert assistant["tokens"] == 4
    assert assistant["latency_ms"] is not None


def test_chat_error_is_reported(app_env, monkeypatch):
    with _make_client(monkeypatch, FakeOllama()) as c:
        conv_id = _new_conversation(c).json()["id"]
    with _make_client(monkeypatch, FailingOllama()) as c:
        with c.stream("POST", f"/api/chats/{conv_id}/messages", json={"content": "Hola"}) as r:
            text = "".join(r.iter_text())
    assert '"type": "error"' in text


def test_thinking_is_streamed_and_persisted(app_env, monkeypatch):
    fake = FakeOllama(tokens=["42"], thinking=["pensando", "..."])
    with _make_client(monkeypatch, fake) as c:
        conv_id = _new_conversation(c).json()["id"]
        with c.stream("POST", f"/api/chats/{conv_id}/messages", json={"content": "2+40?"}) as r:
            text = "".join(r.iter_text())
        detail = c.get(f"/api/chats/{conv_id}").json()
    assert '"type": "thinking"' in text
    assistant = next(m for m in detail["messages"] if m["role"] == "assistant")
    assert assistant["content"] == "42"
    assert assistant["thinking"] == "pensando..."


def test_export_markdown(client):
    conv_id = _new_conversation(client).json()["id"]
    with client.stream("POST", f"/api/chats/{conv_id}/messages", json={"content": "Hola"}) as r:
        "".join(r.iter_text())
    md = client.get(f"/api/chats/{conv_id}/export", params={"format": "md"})
    assert md.status_code == 200
    assert "# Prueba" in md.text
    assert "## Asistente" in md.text


def test_export_json(client):
    conv_id = _new_conversation(client).json()["id"]
    body = client.get(f"/api/chats/{conv_id}/export", params={"format": "json"}).json()
    assert body["id"] == conv_id
    assert "messages" in body
