"""Tests for the system-prompt library."""

from __future__ import annotations


def test_seeded_prompts_present(client):
    body = client.get("/api/prompts").json()
    names = {p["name"] for p in body}
    assert "Default assistant" in names
    assert "Senior engineer" in names


def test_create_and_delete_prompt(client):
    resp = client.post("/api/prompts", json={"name": "Mi prompt", "content": "Responde en JSON."})
    assert resp.status_code == 201
    prompt_id = resp.json()["id"]

    assert client.delete(f"/api/prompts/{prompt_id}").status_code == 204
    assert client.delete(f"/api/prompts/{prompt_id}").status_code == 404


def test_duplicate_prompt_conflicts(client):
    payload = {"name": "Duplicado", "content": "x"}
    assert client.post("/api/prompts", json=payload).status_code == 201
    assert client.post("/api/prompts", json=payload).status_code == 409


def test_prompt_validation(client):
    assert client.post("/api/prompts", json={"name": "", "content": "x"}).status_code == 422
