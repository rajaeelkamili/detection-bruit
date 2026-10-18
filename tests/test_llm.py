import io
import json
import urllib.error

import pytest

from noise_detect import llm


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return json.dumps(self.payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http_error(code, message=""):
    return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(json.dumps({"error": {"message": message}}).encode()))


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for k in ("GROQ_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(llm.C, "LLM_PROVIDER", "auto")


def test_groq_request_is_openai_compatible_and_text_is_extracted():
    seen = {}

    def opener(req, timeout):
        seen["req"] = req
        return FakeResponse({"choices": [{"message": {"content": " Résumé ok "}}]})

    out = llm.summarize("[Rajae · information] bonjour", provider_name="groq", key="gsk-test", opener=opener)
    req, body = seen["req"], json.loads(seen["req"].data.decode("utf-8"))
    assert out == "Résumé ok"
    assert req.full_url == "https://api.groq.com/openai/v1/chat/completions"
    assert req.get_header("Authorization") == "Bearer gsk-test" and req.get_header("User-agent")
    assert body["model"] == llm.C.GROQ_MODEL and "<transcription>" in body["messages"][0]["content"]


def test_gemini_request_and_response_parsing():
    seen = {}

    def opener(req, timeout):
        seen["req"] = req
        return FakeResponse({"candidates": [{"content": {"parts": [{"text": "Bonjour "}, {"text": "à tous"}]}}]})

    out = llm.summarize("[A · information] texte", provider_name="gemini", key="AIza-test", model="gemini-x", opener=opener)
    req = seen["req"]
    assert out == "Bonjour à tous"
    assert req.full_url == "https://generativelanguage.googleapis.com/v1beta/models/gemini-x:generateContent"
    assert req.get_header("X-goog-api-key") == "AIza-test"
    assert "texte" in json.loads(req.data.decode("utf-8"))["contents"][0]["parts"][0]["text"]


def test_gemini_blocked_answer_is_explained():
    opener = lambda req, timeout: FakeResponse({"promptFeedback": {"blockReason": "SAFETY"}})
    with pytest.raises(RuntimeError, match="SAFETY"):
        llm.summarize("texte", provider_name="gemini", key="k", opener=opener)


def test_anthropic_still_works():
    seen = {}

    def opener(req, timeout):
        seen["req"] = req
        return FakeResponse({"content": [{"type": "text", "text": "ok"}]})

    assert llm.summarize("texte", provider_name="anthropic", key="sk", opener=opener) == "ok"
    assert seen["req"].get_header("X-api-key") == "sk"


def test_provider_is_chosen_from_the_available_key(monkeypatch):
    assert llm.provider() is None and not llm.available() and llm.label() == ""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a")
    assert llm.provider() == "anthropic"
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    assert llm.provider() == "gemini"
    monkeypatch.setenv("GROQ_API_KEY", "q")
    assert llm.provider() == "groq" and "gratuit" in llm.label()
    monkeypatch.setattr(llm.C, "LLM_PROVIDER", "gemini")
    assert llm.provider() == "gemini"


def test_a_retired_model_falls_back_to_the_next_one():
    tried = []

    def opener(req, timeout):
        model = req.full_url.split("/models/")[1].split(":")[0]
        tried.append(model)
        if len(tried) < 3:
            raise http_error(404, "models/x is not found")
        return FakeResponse({"candidates": [{"content": {"parts": [{"text": "ok"}]}}]})

    assert llm.summarize("texte", provider_name="gemini", key="k", opener=opener) == "ok"
    assert len(tried) == 3 and len(set(tried)) == 3


def test_readable_errors():
    with pytest.raises(RuntimeError, match="Limite gratuite"):
        llm.summarize("texte", provider_name="groq", key="k", opener=lambda r, timeout: (_ for _ in ()).throw(http_error(429)))
    with pytest.raises(RuntimeError, match="Clé refusée"):
        llm.summarize("texte", provider_name="groq", key="k", opener=lambda r, timeout: (_ for _ in ()).throw(http_error(401)))
    with pytest.raises(RuntimeError, match="Pas de connexion"):
        llm.summarize("texte", provider_name="groq", key="k",
                      opener=lambda r, timeout: (_ for _ in ()).throw(urllib.error.URLError("offline")))
    with pytest.raises(RuntimeError, match="Aucun modèle disponible"):
        llm.summarize("texte", provider_name="anthropic", key="k",
                      opener=lambda r, timeout: (_ for _ in ()).throw(http_error(404, "not found")))


def test_missing_key_and_empty_transcript():
    with pytest.raises(RuntimeError, match="GROQ_API_KEY ou GEMINI_API_KEY"):
        llm.summarize("texte")
    with pytest.raises(RuntimeError, match="Clé GROQ_API_KEY absente"):
        llm.summarize("texte", provider_name="groq")
    with pytest.raises(RuntimeError, match="Rien à résumer"):
        llm.summarize("   ", provider_name="groq", key="k")


def _router(models_payload, accepted):
    """Opener simulé : liste de modèles (GET) et discussion (POST) qui n'accepte que `accepted`."""
    calls = []

    def opener(req, timeout):
        if req.get_method() == "GET":
            return FakeResponse(models_payload)
        model = json.loads(req.data.decode("utf-8"))["model"]
        calls.append(model)
        if model not in accepted:
            raise http_error(404, f"The model `{model}` does not exist or you do not have access to it.")
        return FakeResponse({"choices": [{"message": {"content": "<think>je réfléchis</think>Résumé final"}}]})
    return opener, calls


def test_groq_discovers_a_model_the_key_can_use():
    payload = {"data": [{"id": "whisper-large-v3"}, {"id": "meta-llama/llama-guard-4-12b"},
                        {"id": "openai/gpt-oss-20b"}, {"id": "qwen/qwen3-32b"}]}
    opener, calls = _router(payload, accepted={"qwen/qwen3-32b"})
    out = llm.summarize("texte", provider_name="groq", key="k", opener=opener)
    assert out == "Résumé final"                                  # le raisonnement <think> est retiré
    assert calls[:2] == [llm.C.GROQ_MODEL, "llama-3.1-8b-instant"] and calls[-1] == "qwen/qwen3-32b"
    assert "whisper-large-v3" not in calls and "meta-llama/llama-guard-4-12b" not in calls
    assert llm.last_model == "qwen/qwen3-32b"


def test_error_lists_the_models_when_none_answers():
    payload = {"data": [{"id": "openai/gpt-oss-20b"}, {"id": "qwen/qwen3-32b"}]}
    opener, _ = _router(payload, accepted=set())
    with pytest.raises(RuntimeError, match="gpt-oss-20b"):
        llm.summarize("texte", provider_name="groq", key="k", opener=opener)


def test_empty_model_list_is_explained():
    opener, _ = _router({"data": []}, accepted=set())
    with pytest.raises(RuntimeError, match="aucun modèle de discussion"):
        llm.summarize("texte", provider_name="groq", key="k", opener=opener)


def test_gemini_discovery_keeps_text_models_that_can_generate():
    payload = {"models": [
        {"name": "models/gemini-3.5-flash", "supportedGenerationMethods": ["generateContent"]},
        {"name": "models/gemini-3.5-flash-lite", "supportedGenerationMethods": ["generateContent"]},
        {"name": "models/gemini-3-pro-image", "supportedGenerationMethods": ["generateContent"]},
        {"name": "models/text-embedding-5", "supportedGenerationMethods": ["embedContent"]}]}
    ids = llm.available_models("gemini", "k", opener=lambda req, timeout: FakeResponse(payload))
    assert ids == ["gemini-3.5-flash", "gemini-3.5-flash-lite"]