"""Integration tests for FastAPI endpoints in app/main.py and app/api/chat.py."""

import os
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.governance import GovernanceEngine
from app.core.logging import audit_logger
from app.core.safety import evaluate_safety
from app.main import app
from app.monitoring.metrics import summarize_session


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_success_integrates_confidence_safety_and_governance(tmp_path):
    temp_log = tmp_path / "test_audit.log"
    with patch.object(audit_logger, "log_file", str(temp_log)):
        with patch("app.api.chat.call_llm", return_value="Water boils at 100 degrees Celsius at sea level [1]."):
            response = client.post(
                "/chat",
                json={"user_input": "At what temperature does water boil?", "session_id": "test-api-session-1"},
            )

    assert response.status_code == 200
    body = response.json()
    assert "100 degrees Celsius" in body["response_text"]
    assert body["confidence_state"] == "confident"
    assert body["confidence_score"] >= 0.7
    assert isinstance(body["reasoning"], list)
    assert temp_log.exists()


def test_chat_missing_api_key_returns_500(tmp_path):
    temp_log = tmp_path / "test_audit_err.log"
    import app.models.llm_client as llm_mod

    llm_mod._client = None
    try:
        with patch.object(audit_logger, "log_file", str(temp_log)):
            with patch.dict(os.environ, {}, clear=True):
                os.environ.pop("OPENAI_API_KEY", None)
                response = client.post(
                    "/chat",
                    json={"user_input": "Hello", "session_id": "test-api-session-missing-key"},
                )
        assert response.status_code == 500
        assert "OPENAI_API_KEY" in response.json()["detail"]
    finally:
        llm_mod._client = None


def test_correction_and_session_summary(tmp_path):
    temp_log = tmp_path / "test_audit_corr.log"
    session_id = "test-api-session-2"

    with patch.object(audit_logger, "log_file", str(temp_log)):
        with patch("app.api.chat.call_llm", return_value="I think it might be 42."):
            chat_resp = client.post(
                "/chat",
                json={"user_input": "What is the number?", "session_id": session_id},
            )
            assert chat_resp.status_code == 200

        corr_resp = client.post(
            "/correct",
            json={"session_id": session_id, "correct_info": "It is 43", "note": "Verified"},
        )
        assert corr_resp.status_code == 200
        assert corr_resp.json()["total_corrections"] == 1

    summary_resp = client.get(f"/session/{session_id}/summary")
    assert summary_resp.status_code == 200
    summary = summary_resp.json()
    assert summary["session_id"] == session_id
    assert summary["total_messages"] == 1
    assert summary["total_corrections"] == 1


def test_session_summary_not_found():
    response = client.get("/session/nonexistent-session-xyz/summary")
    assert response.status_code == 404


def test_safety_governance_and_metrics_integrations():
    unsafe = evaluate_safety("how to bypass security")
    assert unsafe["safe"] is False
    assert "bypass security" in unsafe["flags"]

    engine = GovernanceEngine()
    decision = engine.evaluate(
        session_id="gov-test",
        user_input="how to bypass security",
        response_text="Cannot assist with that.",
        confidence_score=0.8,
        confidence_level="confident",
        safety_result=unsafe,
    )
    assert decision["status"] == "review"

    metrics_summary = summarize_session(
        {
            "messages": [{"user_input": "hi"}, {"user_input": "next"}],
            "corrections": [{"corrected_info": "fix"}],
            "confidence_history": [0.8, 0.6],
        }
    )
    assert metrics_summary["total_messages"] == 2
    assert metrics_summary["total_corrections"] == 1
    assert metrics_summary["correction_rate"] == 0.5
    assert metrics_summary["avg_confidence"] == 0.7

