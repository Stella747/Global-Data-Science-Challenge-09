"""Rule-based chat (spec .kiro/specs/chat).

    answer(message, filters=None) -> dict   (the ChatResponse of docs/contracts.md section 6)

The Rule_Interpreter (rules.py) picks an Intent, the responder (responder.py) runs
it through the Query_Engine tools and words the result. A model-based interpreter
can replace `interpret` later: it only has to return the same Interpretation.
"""
from __future__ import annotations

import re

from backend.services.chat import responder, rules

MAX_MESSAGE = 500
_ISO3 = re.compile(r"^[A-Za-z]{3}$")


def _strings(value) -> list[str] | None:
    if isinstance(value, list) and all(isinstance(x, str) for x in value):
        return [x.strip() for x in value if x.strip()]
    return None


def sanitise_filters(filters) -> dict:
    """Keep the known filter keys with valid values; unknown keys are ignored and invalid values treated as absent."""
    if not isinstance(filters, dict):
        return {}
    out: dict = {}
    for key in ("datasets", "categories", "gapTypes"):
        value = _strings(filters.get(key))
        if value is not None:
            out[key] = value
    country = filters.get("country")
    if isinstance(country, str) and _ISO3.match(country.strip()):
        out["country"] = country.strip().upper()
    if isinstance(filters.get("nameQuery"), str):
        out["nameQuery"] = filters["nameQuery"][:100]
    if isinstance(filters.get("gapsMode"), bool):
        out["gapsMode"] = filters["gapsMode"]
    # Several countries selected, and the name of a custom region defined in chat (26 Nov).
    countries = _strings(filters.get("countries"))
    if countries is not None:
        codes = [c.upper() for c in countries if _ISO3.match(c)][:25]
        if codes:
            out["countries"] = codes
    name = filters.get("regionName")
    if isinstance(name, str) and name.strip() and out.get("countries"):
        out["regionName"] = name.strip()[:60]
    return out


def answer(message: str, filters=None) -> dict:
    """Answer one message with the rules. The caller checks the message length (the API returns 422)."""
    clean = sanitise_filters(filters)
    interpretation = rules.interpret(message, clean)
    return responder.respond(interpretation, clean)


def answer_with_engine(message: str, filters=None, history=None, session: str | None = None) -> dict:
    """Answer with the Bedrock agent when it is enabled and allowed, else with the rules.

    Adds `engine` ("agent" or "rules"), `citations` (list) and `fallback_reason`
    (why the rules answered: disabled, limit, budget, timeout, throttled,
    access_denied, unavailable, grounding, ... or None when the agent answered).
    """
    from backend.services.chat import agent, agent_config, limits  # lazy: the agent is optional

    from backend.services import guardrails  # noqa: PLC0415

    cfg = agent_config.load()
    reason = None
    if not cfg["enabled"]:
        reason = "disabled"
    else:
        # Guardrails (backend/config/guardrails.json): a message that tries to change the assistant's
        # instructions, or is about nothing this tool does, never reaches the model; the rules answer.
        rule = guardrails.refusal_rule(message, filters, history)
        key = (session or "anonymous")[:64]
        reason = f"guardrail:{rule}" if rule else limits.check(key, cfg["limits"])
        # "How do I draw an area?" is answered with fixed text about this page's controls (the model
        # cannot see them), so the rules answer it and the model is not called (6 Dec).
        if reason is None and rules.interpret(message, sanitise_filters(filters)).intent == "how_to":
            reason = "how_to"
        if reason is None:
            try:
                result = agent.run(message, sanitise_filters(filters), history, cfg, session=key)
                return {**result, "engine": "agent", "citations": [], "fallback_reason": None}
            except agent.AgentFallback as exc:
                reason = exc.reason
    result = answer(message, filters)
    if reason in ("limit", "budget"):
        result["reply"] += " (The AI assistant is paused for now, so this answer comes from the built-in rules.)"
    return {**result, "engine": "rules", "citations": [], "fallback_reason": reason}
