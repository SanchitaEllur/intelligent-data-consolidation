from io import BytesIO

import pytest

import assistant_advice as advice
from matching import FEATURES


def test_dotenv_transport_and_precedence(monkeypatch, tmp_path):
    config = tmp_path / ".env"
    monkeypatch.setattr(advice, "ENV_FILE", config)
    for key in (*advice.CONFIG_KEYS, "ENTITY360_MODE"):
        monkeypatch.delenv(key, raising=False)
    config.write_text("LLM_API_KEY=stub\nLLM_BASE_URL=https://example.invalid/v1\nLLM_MODEL='model'\n")
    assert advice.provider_config()[1:] == ("https://example.invalid/v1", "model")
    monkeypatch.setenv("LLM_BASE_URL", "http://example.invalid")
    assert advice.provider_config() is None
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:8000/v1")
    assert advice.provider_config() is not None
    monkeypatch.setenv("ENTITY360_MODE", "production")
    assert advice.provider_config() is None


def test_local_fallback(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setattr(advice, "urlopen", lambda *args, **kwargs: pytest.fail("Unexpected external call"))
    row = dict.fromkeys(FEATURES, 0)
    row["Legal unit conflicts"] = 1
    assert advice.explain(row,"ML")["recommendation"] == "keep_separate"


@pytest.mark.parametrize("candidate,expected", [
    ({"recommendation":"verify_independently","evidence":["Name similarity"]}, "provider_validated"),
    ({"recommendation":"verify_independently","evidence":["Registry confirmed"]}, "fallback_unsupported"),
    ({"recommendation":"approve","evidence":["Name similarity"]}, "fallback_unsupported"),
])
def test_provider_stub(monkeypatch,candidate,expected):
    import json
    body = json.dumps({"choices":[{"message":{"content":json.dumps(candidate)}}]}).encode()
    for env in ["LLM_API_KEY","LLM_MODEL","LLM_BASE_URL"]:
        monkeypatch.setenv(env, "https://example.invalid" if env.endswith("URL") else "stub")
    monkeypatch.setattr(advice, "urlopen", lambda req,timeout: BytesIO(body))
    row = dict.fromkeys(FEATURES, 0)
    row.update({"ML":.8, "Name similarity":.95})
    result = advice.explain(row,"ML")
    assert result["status"] == expected and result["evidence"] == ["Name similarity"]
    assert advice.explain(row,"ML",protected=True)["recommendation"] == "keep_separate"
