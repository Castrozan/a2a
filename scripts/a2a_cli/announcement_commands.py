from __future__ import annotations

import argparse
import json
import os
import shutil
import time

from announcements import (
    DELIVERED_DIRECTORY_NAME,
    MESSAGE_FILE_NAME,
    announcement_identifiers,
    announcements_directory,
    read_announcement,
)

from .peer_transport import PeerRequestFailure
from .sender_identity import resolve_sender_name, validated_sender_name

DEFAULT_ANNOUNCEMENT_HOURS = 168.0


def remove_expired_announcements() -> None:
    for identifier in announcement_identifiers():
        if read_announcement(identifier)["expires_at"] <= time.time():
            shutil.rmtree(os.path.join(announcements_directory(), identifier))


def command_announce(arguments: argparse.Namespace, agent_directory: dict) -> int:
    text = arguments.text.strip()
    if not text:
        raise PeerRequestFailure("announcement text must not be empty")
    if arguments.hours <= 0:
        raise PeerRequestFailure("--hours must be above zero")
    sender = validated_sender_name(
        arguments.sender or resolve_sender_name(agent_directory)
    )
    remove_expired_announcements()
    identifier = str(time.time_ns())
    published = os.path.join(announcements_directory(), identifier)
    draft = f"{published}.draft"
    os.makedirs(os.path.join(draft, DELIVERED_DIRECTORY_NAME), mode=0o700)
    with open(os.path.join(draft, MESSAGE_FILE_NAME), "w") as message_file:
        json.dump(
            {
                "sender": sender,
                "text": text,
                "expires_at": time.time() + arguments.hours * 3600,
            },
            message_file,
        )
    os.rename(draft, published)
    print(identifier)
    return 0


def command_announcements(arguments: argparse.Namespace, agent_directory: dict) -> int:
    remove_expired_announcements()
    for identifier in announcement_identifiers():
        message = read_announcement(identifier)
        delivered = os.listdir(
            os.path.join(
                announcements_directory(), identifier, DELIVERED_DIRECTORY_NAME
            )
        )
        print(
            json.dumps(
                {"id": identifier, **message, "delivered_to": sorted(delivered)},
                indent=2,
            )
        )
    return 0


def command_withdraw(arguments: argparse.Namespace, agent_directory: dict) -> int:
    if arguments.announcement_id not in announcement_identifiers():
        raise PeerRequestFailure(f"no announcement {arguments.announcement_id}")
    shutil.rmtree(os.path.join(announcements_directory(), arguments.announcement_id))
    return 0
