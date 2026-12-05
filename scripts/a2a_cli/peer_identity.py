from __future__ import annotations

from catalog import select_servant_for_session
from interactive_session_detection import is_inside_a_clawde_agent_workspace


def with_servant(entry: dict) -> dict:
    session_identifier = entry.get("sessionId")
    if not session_identifier:
        return entry
    if is_inside_a_clawde_agent_workspace(entry.get("cwd") or ""):
        return entry
    return {**entry, "servant": select_servant_for_session(session_identifier)["name"]}


def with_peer_identities(agent_directory: dict) -> dict:
    return {name: with_servant(entry) for name, entry in agent_directory.items()}
