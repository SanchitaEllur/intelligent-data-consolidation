"""Structured advisory output with deterministic evidence validation."""
import json
import os
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from access import deployment_mode
from matching import FEATURES

PROMPT_VERSION = "entity360-advice-v1"
PROMPT = """Return one JSON object with exactly recommendation and evidence.
recommendation must equal required_recommendation. evidence is a list of 1 to 3
distinct keys copied from supported_evidence. For keep_separate cite a conflict.
For inspect_shared_id cite Verified ID agrees. Never add prose or other fields."""

CONFIG_KEYS = ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL")
ENV_FILE = Path(__file__).with_name(".env")


def provider_config():
    if deployment_mode() != "demo":
        return None
    local = {}
    try:
        for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() in CONFIG_KEYS:
                value = value.strip()
                if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
                    value = value[1:-1]
                local[name.strip()] = value
    except (OSError, UnicodeError):
        pass
    key, url, model = (os.getenv(name, local.get(name, "")).strip() for name in CONFIG_KEYS)
    try:
        endpoint = urlsplit(url)
        secure = endpoint.scheme == "https" or (
            endpoint.scheme == "http" and endpoint.hostname in {"localhost","127.0.0.1","::1"})
        if (key and model and secure and endpoint.hostname and not endpoint.username
                and not endpoint.password and not endpoint.query and not endpoint.fragment):
            return key, url.rstrip("/"), model
    except ValueError:
        pass
    return None


def evidence_claims(row):
    return {key: round(float(row[key]), 3) for key in FEATURES if row[key] > 0}


def recommendation(facts):
    if any(key in facts for key in FEATURES[-2:]):
        return "keep_separate"
    return "inspect_shared_id" if "Verified ID agrees" in facts else "verify_independently"


ACTIONS = {
    "keep_separate": "Keep the records separate. Check the conflicting verified attributes.",
    "inspect_shared_id": "Inspect the common verified ID and confirm the legal entity.",
    "verify_independently": "Check an independent source before approving a match.",
}


def validate(candidate, facts):
    if not isinstance(candidate, dict) or set(candidate) != {"recommendation", "evidence"}:
        return False
    keys = candidate["evidence"]
    action = recommendation(facts)
    if candidate["recommendation"] != action or not isinstance(keys, list):
        return False
    if len(keys) > 3 or any(not isinstance(k, str) or k not in facts for k in keys):
        return False
    return (len(set(keys)) == len(keys) and (bool(keys) or not facts)
            and (action != "keep_separate" or any(k in FEATURES[-2:] for k in keys))
            and (action != "inspect_shared_id" or "Verified ID agrees" in keys))


def explain(row, method, *, allow_provider=True, protected=False):
    facts = evidence_claims(row)
    action = recommendation(facts)
    keys = [k for k in (*FEATURES[-2:], "Verified ID agrees", *FEATURES[:4], "Legal unit agrees") if k in facts]
    answer = dict(recommendation=action, evidence=keys[:3])
    status = "local"
    model_used = ""
    if protected:
        return dict(recommendation="keep_separate", evidence=answer["evidence"],
                    guidance="Keep records separate under the current policy. Inspect the cluster or rejection history.",
                    protected=True, values=facts, status=status, model=model_used, prompt=PROMPT_VERSION)
    config = provider_config() if allow_provider and facts else None
    if config:
        key, url, model = config
        model_used = model
        payload = {"model": model, "messages": [
            {"role":"system","content":PROMPT},
            {"role":"user","content":json.dumps({"method":method,"score":float(row[method]),
                "supported_evidence":facts,"required_recommendation":action})}]}
        try:
            req = Request(url+"/chat/completions", data=json.dumps(payload).encode(),
                          headers={"Content-Type":"application/json"})
            req.add_unredirected_header("Authorization", "Bearer "+key)
            with urlopen(req, timeout=8) as response:
                body = json.loads(response.read(64_001))
            candidate = json.loads(body["choices"][0]["message"]["content"])
            if validate(candidate, facts):
                answer, status = candidate, "provider_validated"
            else:
                status = "fallback_unsupported"
        except (OSError, ValueError, KeyError, IndexError, TypeError, HTTPException):
            status = "fallback_unavailable"
    return dict(**answer, guidance=ACTIONS[action], values=facts, protected=False,
                status=status, model=model_used, prompt=PROMPT_VERSION)
