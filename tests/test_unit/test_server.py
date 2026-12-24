"""The stdio server answers a client over JSON-RPC, with no network."""

import io
import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from niu_assistant import server


def replies(*requests: dict) -> list[dict]:
    """What the server writes back for these requests, in order."""
    stdin = io.StringIO(
        "".join(json.dumps(request) + "\n" for request in requests)
    )
    stdout = io.StringIO()
    server.serve(stdin, stdout)
    return [json.loads(line) for line in stdout.getvalue().splitlines()]


def request(id_: int, method: str, **params: object) -> dict:
    return {"jsonrpc": "2.0", "id": id_, "method": method, "params": params}


def test_initialize_answers_with_the_version_the_client_asked_for():
    (reply,) = replies(request(1, "initialize", protocolVersion="2024-11-05"))
    assert reply["result"]["protocolVersion"] == "2024-11-05"
    assert reply["result"]["serverInfo"]["name"] == "niu"
    assert "find_docs" in reply["result"]["instructions"]


def test_initialize_falls_back_to_the_newest_version_it_speaks():
    (reply,) = replies(request(1, "initialize", protocolVersion="1999-01-01"))
    assert reply["result"]["protocolVersion"] == server.PROTOCOL_VERSIONS[0]


def test_a_notification_gets_no_reply():
    assert (
        replies({"jsonrpc": "2.0", "method": "notifications/initialized"})
        == []
    )


def test_tools_list_names_both_tools():
    (reply,) = replies(request(1, "tools/list"))
    names = [tool["name"] for tool in reply["result"]["tools"]]
    assert names == ["find_docs", "read_doc"]


def test_find_docs_returns_its_hits_as_text():
    (reply,) = replies(
        request(
            1, "tools/call", name="find_docs", arguments={"query": "SLURM"}
        )
    )
    assert not reply["result"].get("isError")
    hits = json.loads(reply["result"]["content"][0]["text"])
    assert hits and all("link" in hit for hit in hits)


def test_an_unknown_page_is_an_error_the_model_can_read():
    (reply,) = replies(
        request(1, "tools/call", name="read_doc", arguments={"id": "nope"})
    )
    assert reply["result"]["isError"] is True
    assert "find_docs" in reply["result"]["content"][0]["text"]
    assert "error" not in reply


@pytest.mark.parametrize(
    ("name", "arguments"),
    [("read_doc", {}), ("no_such_tool", {})],
)
def test_a_bad_call_is_an_error_result(name, arguments):
    (reply,) = replies(
        request(1, "tools/call", name=name, arguments=arguments)
    )
    assert reply["result"]["isError"] is True


def test_an_unknown_method_is_a_json_rpc_error():
    (reply,) = replies(request(1, "resources/list"))
    assert reply["error"]["code"] == -32601


def test_a_line_that_is_not_json_is_a_parse_error():
    stdout = io.StringIO()
    server.serve(io.StringIO("{not json\n"), stdout)
    assert json.loads(stdout.getvalue())["error"]["code"] == -32700


def test_ping_is_answered_empty():
    (reply,) = replies(request(1, "ping"))
    assert reply["result"] == {}


def test_the_module_answers_as_a_subprocess() -> None:
    """`.mcp.json` runs `python -m niu_assistant.server`, not `serve()`."""
    request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {}},
    }
    finished = subprocess.run(
        [sys.executable, "-m", "niu_assistant.server"],
        input=json.dumps(request) + "\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=Path(__file__).resolve().parents[2],
        check=True,
    )
    reply = json.loads(finished.stdout)
    assert reply["result"]["serverInfo"]["name"] == "niu"


def test_the_launch_command_pins_the_python_the_package_needs() -> None:
    """`uv run --no-project` ignores `requires-python`, so the command must
    carry the floor itself or the server dies on 3.10 with no tools."""
    root = Path(__file__).resolve().parents[2]
    pyproject = tomllib.loads((root / "pyproject.toml").read_text())
    floor = pyproject["project"]["requires-python"]

    config = json.loads((root / ".mcp.json").read_text())
    args = config["mcpServers"]["niu"]["args"]
    assert "--python" in args, args
    pinned = args[args.index("--python") + 1]

    def minor(spec: str) -> tuple[int, ...]:
        """(major, minor) of a `>=X.Y[.Z]` floor."""
        return tuple(int(n) for n in spec.lstrip(">=").split("."))[:2]

    assert minor(pinned) >= minor(floor), (
        f"`.mcp.json` allows {pinned}, but the package needs {floor}"
    )
