"""The chat answers with the rules when the Bedrock client cannot be built (3 Dec).

Before: agent.run built the client outside its try, so AgentUnavailable (no credentials, no boto3)
escaped and POST /api/chat returned 500. Found on a local server with the agent enabled and no
credentials; not seen live, where the task has a role.
"""
import pytest
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.services import chat
from backend.services.chat import agent, agent_config, bedrock_client


@pytest.fixture
def agent_on_without_client(monkeypatch):
    cfg = {**agent_config.load(), "enabled": True}
    monkeypatch.setattr(agent_config, "load", lambda: cfg)

    def no_client(region, timeout):
        raise bedrock_client.AgentUnavailable("access_denied")

    monkeypatch.setattr(bedrock_client, "get_client", no_client)
    return cfg


def test_run_turns_a_failed_client_into_a_fallback(agent_on_without_client):
    with pytest.raises(agent.AgentFallback) as e:
        agent.run("How protected is Fiji?", {}, [], agent_on_without_client)
    assert e.value.reason == "access_denied"


def test_chat_answers_with_the_rules(agent_on_without_client):
    out = chat.answer_with_engine("How protected is Fiji?")
    assert out["engine"] == "rules" and out["fallback_reason"] == "access_denied" and "Fiji" in out["reply"]


def test_route_returns_200_not_500(agent_on_without_client):
    r = TestClient(app).post("/api/chat", json={"message": "How protected is Fiji?"})
    assert r.status_code == 200 and r.json()["engine"] == "rules"
