from __future__ import annotations

import os

from catalog import select_servant_for_session
from interactive_session_detection import is_clawde_background_agent_session

from .peer_transport import PeerRequestFailure

SENDING_PANE_VARIABLES = ("HERDR_PANE_ID", "REX_BLOCK")


def sending_directory_entry(agent_directory: dict) -> dict:
    agents_by_pane_identifier = {
        agent["paneId"]: agent
        for agent in agent_directory.values()
        if agent.get("paneId")
    }
    for variable in SENDING_PANE_VARIABLES:
        agent = agents_by_pane_identifier.get(os.environ.get(variable))
        if agent:
            return agent
    return {}


def sending_session_identifier(sending_entry: dict) -> str | None:
    native_session_identifier = os.environ.get("CODEX_THREAD_ID")
    if native_session_identifier:
        return native_session_identifier
    session_identifier = sending_entry.get("sessionId")
    return session_identifier if isinstance(session_identifier, str) else None


def interactive_sender_name(sending_entry: dict) -> str | None:
    if os.environ.get("OPENCLAW_GATEWAY_PORT") or is_clawde_background_agent_session():
        return None
    session_identifier = sending_session_identifier(sending_entry)
    if not session_identifier:
        return None
    return select_servant_for_session(session_identifier)["name"]


def resolve_sender_name(agent_directory: dict) -> str:
    background_agent_name = os.environ.get("CLAWDE_AGENT_NAME")
    if background_agent_name:
        return background_agent_name
    sending_entry = sending_directory_entry(agent_directory)
    sender_name = interactive_sender_name(sending_entry) or sending_entry.get("name")
    if not sender_name:
        raise PeerRequestFailure(
            "cannot identify the sender; use --sender with your current Servant "
            "or harness session name"
        )
    return sender_name


def validated_sender_name(sender_name: str) -> str:
    normalized_name = sender_name.strip()
    if not normalized_name or "\r" in normalized_name or "\n" in normalized_name:
        raise PeerRequestFailure("sender must be a nonempty, single-line name")
    return normalized_name


def signed_input_text(
    input_text: str, sender_name: str | None, agent_directory: dict
) -> str:
    if not input_text.strip():
        raise PeerRequestFailure("task text must not be empty")
    if sender_name is None:
        sender_name = resolve_sender_name(agent_directory)
    name = validated_sender_name(sender_name)
    signature = f" — {name}"
    already_signed = input_text.startswith(f"[{name}]") or input_text.rstrip().endswith(
        signature
    )
    return input_text if already_signed else f"{input_text}{signature}"
