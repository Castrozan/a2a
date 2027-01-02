from __future__ import annotations

import argparse
import json
import sys

from .peer_transport import (
    acknowledge_peer_notification,
    cancel_task_on_peer,
    notify_peer,
    poll_task_until_terminal,
    read_peer_inbox,
    read_task_from_peer,
    resolve_peer_endpoint,
    submit_task_to_peer,
)
from .sender_identity import (
    resolve_sender_name,
    sending_directory_entry,
    signed_input_text,
    validated_sender_name,
)


def peer_directory_row(name: str, agent: dict) -> str:
    return "\t".join(
        [
            name,
            agent.get("servant") or "-",
            agent.get("harness", ""),
            agent.get("paneId", ""),
            agent.get("sessionId") or "-",
            agent.get("description", ""),
        ]
    )


def command_list(arguments: argparse.Namespace, agent_directory: dict) -> int:
    if not agent_directory:
        print(
            "the a2a daemon is running but no pane is hosting an agent right now",
            file=sys.stderr,
        )
        return 1
    if arguments.json:
        print(json.dumps(agent_directory, indent=2))
        return 0
    for name, agent in sorted(agent_directory.items()):
        print(peer_directory_row(name, agent))
    return 0


def command_send(arguments: argparse.Namespace, agent_directory: dict) -> int:
    endpoint = resolve_peer_endpoint(agent_directory, arguments.agent)
    input_text = signed_input_text(arguments.text, arguments.sender, agent_directory)
    print(submit_task_to_peer(endpoint, input_text)["id"])
    return 0


def command_notify(arguments: argparse.Namespace, agent_directory: dict) -> int:
    endpoint = resolve_peer_endpoint(agent_directory, arguments.agent)
    sending_entry = sending_directory_entry(agent_directory)
    receipt = notify_peer(endpoint, arguments.sender, arguments.text, sending_entry)
    print(json.dumps(receipt, indent=2))
    if not sending_entry:
        print(
            "a2a: sent from outside a session on this machine, so nobody is told if "
            f"it waits; a2a inbox {arguments.agent} shows it until it is delivered",
            file=sys.stderr,
        )
    return 0


def command_whoami(arguments: argparse.Namespace, agent_directory: dict) -> int:
    print(
        validated_sender_name(arguments.sender)
        if arguments.sender
        else resolve_sender_name(agent_directory)
    )
    return 0


def command_inbox(arguments: argparse.Namespace, agent_directory: dict) -> int:
    endpoint = resolve_peer_endpoint(agent_directory, arguments.agent)
    print(json.dumps(read_peer_inbox(endpoint), indent=2))
    return 0


def command_acknowledge(arguments: argparse.Namespace, agent_directory: dict) -> int:
    endpoint = resolve_peer_endpoint(agent_directory, arguments.agent)
    print(
        json.dumps(
            acknowledge_peer_notification(endpoint, arguments.notification_id), indent=2
        )
    )
    return 0


def command_ask(arguments: argparse.Namespace, agent_directory: dict) -> int:
    endpoint = resolve_peer_endpoint(agent_directory, arguments.agent)
    input_text = signed_input_text(arguments.text, arguments.sender, agent_directory)
    submitted_task = submit_task_to_peer(endpoint, input_text)
    finished_task = poll_task_until_terminal(
        endpoint, submitted_task["id"], arguments.timeout_seconds
    )
    print(finished_task.get("output", ""))
    return 0 if finished_task.get("state") == "completed" else 1


def command_status(arguments: argparse.Namespace, agent_directory: dict) -> int:
    endpoint = resolve_peer_endpoint(agent_directory, arguments.agent)
    print(json.dumps(read_task_from_peer(endpoint, arguments.task_id), indent=2))
    return 0


def command_cancel(arguments: argparse.Namespace, agent_directory: dict) -> int:
    endpoint = resolve_peer_endpoint(agent_directory, arguments.agent)
    print(cancel_task_on_peer(endpoint, arguments.task_id).get("state", "unknown"))
    return 0
