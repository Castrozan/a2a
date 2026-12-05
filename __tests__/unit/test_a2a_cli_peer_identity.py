import argparse
import json

import pytest
from a2a_cli.commands import command_list
from a2a_cli.peer_identity import with_peer_identities
from a2a_cli.peer_transport import PeerRequestFailure, resolve_peer_endpoint
from catalog import select_servant_for_session

INTERACTIVE_SESSION = "a9677e22-a6ea-422a-b267-12231aed691a"
CLAWDE_SESSION = "0b7e1c1d-1f3a-4c55-9d0e-6a3f2b8c4d11"
INTERACTIVE_SERVANT = select_servant_for_session(INTERACTIVE_SESSION)["name"]
REX_BLOCK = "block:01a247bb-125b-77c0-859b-e52f21091eba"


@pytest.fixture
def daemon_directory(monkeypatch, tmp_path):
    workspaces = tmp_path / "clawde"
    (workspaces / "monster").mkdir(parents=True)
    monkeypatch.setenv("CLAWDE_AGENTS_DIRECTORY", str(workspaces))
    return {
        "evals-hillclimb": {
            "name": "evals-hillclimb",
            "endpoint": "http://127.0.0.1:7000/agents/evals-hillclimb",
            "harness": "claude",
            "paneId": REX_BLOCK,
            "sessionId": INTERACTIVE_SESSION,
            "cwd": "/home/operator/.dotfiles",
        },
        "monster": {
            "name": "monster",
            "endpoint": "http://127.0.0.1:7000/agents/monster",
            "harness": "claude",
            "paneId": "wV:pF1",
            "sessionId": CLAWDE_SESSION,
            "cwd": str(workspaces / "monster"),
        },
        "shell-pane": {
            "name": "shell-pane",
            "endpoint": "http://127.0.0.1:7000/agents/shell-pane",
            "harness": "codex",
            "paneId": "wV:pF2",
            "cwd": "/home/operator",
        },
    }


class TestAnnotatingTheDirectory:
    def test_a_clawde_agent_keeps_its_session_id_but_draws_no_servant(
        self, daemon_directory
    ):
        peer = with_peer_identities(daemon_directory)["monster"]
        assert peer["sessionId"] == CLAWDE_SESSION
        assert "servant" not in peer


class TestListing:
    def test_the_text_listing_shows_servant_and_session_or_a_dash(
        self, daemon_directory, capsys
    ):
        command_list(
            argparse.Namespace(json=False), with_peer_identities(daemon_directory)
        )
        rows = {
            line.split("\t")[0]: line.split("\t")
            for line in capsys.readouterr().out.splitlines()
        }
        assert rows["evals-hillclimb"][1:5] == [
            INTERACTIVE_SERVANT,
            "claude",
            REX_BLOCK,
            INTERACTIVE_SESSION,
        ]
        assert rows["shell-pane"][1] == "-"
        assert rows["shell-pane"][4] == "-"

    def test_the_json_listing_carries_the_same_identity(
        self, daemon_directory, capsys
    ):
        command_list(
            argparse.Namespace(json=True), with_peer_identities(daemon_directory)
        )
        listed = json.loads(capsys.readouterr().out)
        assert listed["evals-hillclimb"]["servant"] == INTERACTIVE_SERVANT
        assert listed["evals-hillclimb"]["sessionId"] == INTERACTIVE_SESSION


def peer(name, servant=None, session_identifier=None):
    entry = {
        "name": name,
        "endpoint": f"http://127.0.0.1:7000/agents/{name}",
        "paneId": f"w1:{name}",
    }
    if servant:
        entry["servant"] = servant
    if session_identifier:
        entry["sessionId"] = session_identifier
    return entry


class TestAddressingByIdentity:
    def test_a_servant_name_reaches_its_peer_whatever_its_case(self):
        directory = {"evals-hillclimb": peer("evals-hillclimb", "Iskandar")}
        assert resolve_peer_endpoint(directory, "iskandar").endswith("evals-hillclimb")

    def test_a_session_id_reaches_its_peer(self):
        directory = {
            "evals-hillclimb": peer("evals-hillclimb", "Iskandar", INTERACTIVE_SESSION)
        }
        assert resolve_peer_endpoint(directory, INTERACTIVE_SESSION).endswith(
            "evals-hillclimb"
        )

    def test_a_shared_servant_is_refused_and_every_candidate_is_named(self):
        directory = {
            "first": peer("first", "Iskandar"),
            "second": peer("second", "Iskandar"),
        }
        with pytest.raises(PeerRequestFailure, match="first.*second"):
            resolve_peer_endpoint(directory, "Iskandar")

    def test_a_peer_name_wins_over_another_peers_servant(self):
        directory = {
            "Iskandar": peer("Iskandar"),
            "evals-hillclimb": peer("evals-hillclimb", "Iskandar"),
        }
        assert resolve_peer_endpoint(directory, "Iskandar").endswith("/Iskandar")

    def test_an_unknown_target_lists_peers_with_their_servants(self):
        directory = {"evals-hillclimb": peer("evals-hillclimb", "Iskandar")}
        with pytest.raises(PeerRequestFailure, match="evals-hillclimb \\(Iskandar\\)"):
            resolve_peer_endpoint(directory, "nobody")

    def test_an_empty_target_reaches_no_peer_lacking_a_servant(self):
        directory = {"shell-pane": peer("shell-pane")}
        with pytest.raises(PeerRequestFailure, match="unknown agent"):
            resolve_peer_endpoint(directory, "")
