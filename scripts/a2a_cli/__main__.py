from __future__ import annotations

import argparse
import sys

from .announcement_commands import (
    DEFAULT_ANNOUNCEMENT_HOURS,
    command_announce,
    command_announcements,
    command_withdraw,
)
from .commands import (
    command_acknowledge,
    command_ask,
    command_cancel,
    command_inbox,
    command_list,
    command_notify,
    command_send,
    command_status,
    command_whoami,
)
from .peer_identity import with_peer_identities
from .peer_transport import (
    DEFAULT_ANSWER_TIMEOUT_SECONDS,
    DEFAULT_DAEMON_ENDPOINT,
    PeerRequestFailure,
    once_the_daemon_listens,
    read_agent_directory,
)


COMMANDS_THAT_OUTLAST_A_DAEMON_RESTART = frozenset({"ask", "notify", "send"})
PEER_TARGET_HELP = "peer name, paneId, Servant name, or harness session id"


OVERVIEW = """Talk to any agent session on this machine.

  a2a list                  live sessions: name, Servant, harness, pane, session id, title
  a2a send NAME 'TEXT'      deliver TEXT and print a task id without waiting
  a2a ask NAME 'TEXT'       deliver TEXT, wait for the answer and print it; --timeout-seconds N
  a2a status NAME TASK      read one task
  a2a cancel NAME TASK      interrupt one task and every other task in the same turn
  a2a notify NAME 'TEXT' --sender YOU   deliver TEXT when the session's turn ends, whatever runs in its background;
                                    you get a message if it still waits after five minutes
  a2a announce 'TEXT'       tell every session on this machine, at its next tool call or prompt, without a turn
  a2a announcements         announcements and who received them; a2a withdraw ID ends one
  a2a inbox NAME            read notifications; a2a ack NAME ID acknowledges one
  a2a whoami                the name your messages are signed with

NAME is a session name, Servant, pane id or session id. Names move and two sessions can share a Servant, so run
a2a list right before sending. Text sent to a busy session is typed into its current turn.

For another machine run a2a there over ssh with --sender YOU. Never expose the daemon's port: it has no login."""


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="a2a",
        usage="a2a COMMAND [ARGUMENTS]",
        description=OVERVIEW,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--daemon", default=DEFAULT_DAEMON_ENDPOINT)
    subcommands = parser.add_subparsers(
        dest="command", required=True, prog="a2a", help=argparse.SUPPRESS
    )

    list_parser = subcommands.add_parser(
        "list", help="every agent session the daemon is currently attached to"
    )
    list_parser.add_argument("--json", action="store_true")
    list_parser.set_defaults(handler=command_list)

    send_parser = subcommands.add_parser(
        "send", help="submit a task and print its id without waiting"
    )
    send_parser.add_argument("agent", help=PEER_TARGET_HELP)
    send_parser.add_argument("text")
    send_parser.add_argument(
        "--sender",
        help="current Servant or session name; supply it when calling over ssh",
    )
    send_parser.set_defaults(handler=command_send)

    ask_parser = subcommands.add_parser(
        "ask", help="submit a task and block until the agent answers"
    )
    ask_parser.add_argument("agent", help=PEER_TARGET_HELP)
    ask_parser.add_argument("text")
    ask_parser.add_argument(
        "--sender",
        help="current Servant or session name; supply it when calling over ssh",
    )
    ask_parser.add_argument(
        "--timeout-seconds", type=float, default=DEFAULT_ANSWER_TIMEOUT_SECONDS
    )
    ask_parser.set_defaults(handler=command_ask)

    status_parser = subcommands.add_parser("status", help="read one task by id")
    status_parser.add_argument("agent", help=PEER_TARGET_HELP)
    status_parser.add_argument("task_id")
    status_parser.set_defaults(handler=command_status)

    cancel_parser = subcommands.add_parser("cancel", help="interrupt one running task")
    cancel_parser.add_argument("agent", help=PEER_TARGET_HELP)
    cancel_parser.add_argument("task_id")
    cancel_parser.set_defaults(handler=command_cancel)

    notify_parser = subcommands.add_parser(
        "notify",
        help="deliver a message when the agent's turn ends",
    )
    notify_parser.add_argument("agent", help=PEER_TARGET_HELP)
    notify_parser.add_argument("text")
    notify_parser.add_argument("--sender", required=True, help="sender name")
    notify_parser.set_defaults(handler=command_notify)

    inbox_parser = subcommands.add_parser(
        "inbox", help="read unread peer data without consuming or submitting it"
    )
    inbox_parser.add_argument("agent", help=PEER_TARGET_HELP)
    inbox_parser.set_defaults(handler=command_inbox)

    acknowledge_parser = subcommands.add_parser(
        "ack",
        help="explicitly acknowledge a notification; repeated acknowledgement is safe",
    )
    acknowledge_parser.add_argument("agent", help=PEER_TARGET_HELP)
    acknowledge_parser.add_argument("notification_id")
    acknowledge_parser.set_defaults(handler=command_acknowledge)

    whoami_parser = subcommands.add_parser(
        "whoami", help="print the sender name a2a signs this session's messages with"
    )
    whoami_parser.add_argument(
        "--sender", help="explicit Servant or session name to validate and print"
    )
    whoami_parser.set_defaults(handler=command_whoami)
    announce_parser = subcommands.add_parser(
        "announce",
        help="tell every session, open or new, once, inside work it already does",
    )
    announce_parser.add_argument("text")
    announce_parser.add_argument("--sender", help="current Servant or session name")
    announce_parser.add_argument(
        "--hours",
        type=float,
        default=DEFAULT_ANNOUNCEMENT_HOURS,
        help="how long sessions still receive it, normally 168",
    )
    announce_parser.set_defaults(handler=command_announce)
    announcements_parser = subcommands.add_parser(
        "announcements", help="list announcements and the sessions that received them"
    )
    announcements_parser.set_defaults(handler=command_announcements)
    withdraw_parser = subcommands.add_parser(
        "withdraw", help="stop delivering an announcement"
    )
    withdraw_parser.add_argument("announcement_id")
    withdraw_parser.set_defaults(handler=command_withdraw)
    return parser


def _agent_directory_for(arguments: argparse.Namespace) -> dict:
    if arguments.command not in COMMANDS_THAT_OUTLAST_A_DAEMON_RESTART:
        return read_agent_directory(arguments.daemon)
    return once_the_daemon_listens(lambda: read_agent_directory(arguments.daemon))


def main() -> int:
    arguments = build_argument_parser().parse_args()
    try:
        return arguments.handler(
            arguments, with_peer_identities(_agent_directory_for(arguments))
        )
    except PeerRequestFailure as failure:
        print(f"a2a: {failure}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
