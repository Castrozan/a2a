import pytest
from a2a_cli import sender_identity
from a2a_cli.peer_transport import PeerRequestFailure
from catalog import select_servant_for_session

REX_BLOCK = "block:01a247bb-125b-77c0-859b-e52f21091eba"
SENDER_DIRECTORY = {
    "sender-session": {
        "name": "sender-session",
        "paneId": "w1:p2",
        "sessionId": "reported-session",
    },
    "rex-session": {
        "name": "rex-session",
        "paneId": REX_BLOCK,
        "sessionId": "rex-reported-session",
    },
    "other-session": {"name": "other-session", "paneId": "w1:p3"},
    "Gardas": {"name": "Gardas", "servant": "Gardas", "harness": "grok"},
}


@pytest.fixture(autouse=True)
def isolated_sender_environment(monkeypatch, tmp_path):
    for variable in (
        "CODEX_THREAD_ID",
        "HERDR_PANE_ID",
        "REX_BLOCK",
        "CLAWDE_AGENT_NAME",
        "CLAWDE_AGENTS_DIRECTORY",
        "OPENCLAW_GATEWAY_PORT",
    ):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.chdir(tmp_path)


def test_codex_native_thread_identity_wins_over_the_directory(monkeypatch):
    monkeypatch.setenv("CODEX_THREAD_ID", "native-codex-thread")
    monkeypatch.setenv("HERDR_PANE_ID", "w1:p2")

    assert (
        sender_identity.resolve_sender_name(SENDER_DIRECTORY)
        == select_servant_for_session("native-codex-thread")["name"]
    )


@pytest.mark.parametrize(
    "pane_variables,session_identifier",
    [
        ({"HERDR_PANE_ID": "w1:p2"}, "reported-session"),
        ({"REX_BLOCK": REX_BLOCK}, "rex-reported-session"),
        (
            {"HERDR_PANE_ID": "w9:closed", "REX_BLOCK": REX_BLOCK},
            "rex-reported-session",
        ),
    ],
)
def test_the_sending_pane_takes_the_session_the_daemon_reports_for_it(
    pane_variables, session_identifier, monkeypatch
):
    for variable, value in pane_variables.items():
        monkeypatch.setenv(variable, value)

    assert (
        sender_identity.resolve_sender_name(SENDER_DIRECTORY)
        == select_servant_for_session(session_identifier)["name"]
    )


def test_a_background_agent_keeps_its_name_despite_an_inherited_thread(monkeypatch):
    monkeypatch.setenv("CODEX_THREAD_ID", "parent-thread")
    monkeypatch.setenv("CLAWDE_AGENT_NAME", "steward")

    assert sender_identity.resolve_sender_name({}) == "steward"


def test_a_pane_without_a_reported_session_uses_its_directory_name(monkeypatch):
    monkeypatch.setenv("HERDR_PANE_ID", "w1:p3")

    assert sender_identity.resolve_sender_name(SENDER_DIRECTORY) == "other-session"


@pytest.mark.parametrize("marker", ["OPENCLAW_GATEWAY_PORT", "CLAWDE_AGENT_NAME"])
def test_agents_without_a_servant_use_their_own_directory_name(marker, monkeypatch):
    monkeypatch.setenv(marker, "1234" if marker == "OPENCLAW_GATEWAY_PORT" else "")
    monkeypatch.setenv("CODEX_THREAD_ID", "parent-thread")
    monkeypatch.setenv("HERDR_PANE_ID", "w1:p2")

    assert sender_identity.resolve_sender_name(SENDER_DIRECTORY) == "sender-session"


def test_an_unknown_sender_requires_an_explicit_name():
    with pytest.raises(PeerRequestFailure, match="use --sender"):
        sender_identity.signed_input_text("inspect the result", None, SENDER_DIRECTORY)


def test_remote_identity_needs_no_local_session():
    assert (
        sender_identity.signed_input_text("inspect the result", "Cú Chulainn", {})
        == "inspect the result — Cú Chulainn"
    )


@pytest.mark.parametrize("sender_name", ["", "  ", "first\nsecond", "first\rsecond"])
def test_invalid_sender_names_are_rejected(sender_name):
    with pytest.raises(PeerRequestFailure, match="single-line"):
        sender_identity.signed_input_text("inspect the result", sender_name, {})


@pytest.mark.parametrize("input_text", ["", "  "])
def test_empty_tasks_cannot_become_a_signature_only(input_text):
    with pytest.raises(PeerRequestFailure, match="task text must not be empty"):
        sender_identity.signed_input_text(input_text, "Sasaki Kojirou", {})
