"""Reasoning effort of the agents: the level of the category, adapted to what the model accepts (.ai/llm.yaml)."""
from __future__ import annotations

import sys

EFFORTS = ("low", "medium", "high", "xhigh", "max")  # lowest first; Claude and OpenAI models accept them all


def category_effort(llm: dict, category: str) -> str | None:
    """Reasoning effort of a category; None (no `effort` line) leaves the choice to the tool."""
    effort = llm["categories"][category].get("effort")
    if effort is not None and effort not in EFFORTS:
        sys.exit(f".ai/llm.yaml: category '{category}': effort '{effort}' must be one of {', '.join(EFFORTS)}")
    return effort


def effort_levels(llm: dict, ref: str) -> list[str]:
    """Levels a model accepts, lowest first: `efforts` of its provider, one list or a map per model."""
    provider, _, model = ref.partition("/")
    conf = llm["providers"][provider].get("efforts") or []
    levels = (conf.get(model) or []) if isinstance(conf, dict) else conf
    if unknown := [level for level in levels if level not in EFFORTS]:
        sys.exit(f".ai/llm.yaml: provider '{provider}': efforts {unknown} must be among {', '.join(EFFORTS)}")
    return sorted(levels, key=EFFORTS.index)


def model_effort(llm: dict, tool: str, ref: str, effort: str | None) -> str | None:
    """Level written for a model: the wanted one, else the next one up it accepts, else its highest.
    None when its levels are not declared: OpenCode ignores an unknown level without a word."""
    if effort is None or tool == "claude":  # Claude models accept every level
        return effort
    levels = effort_levels(llm, ref)
    return next((level for level in levels if EFFORTS.index(level) >= EFFORTS.index(effort)),
                levels[-1] if levels else None)
