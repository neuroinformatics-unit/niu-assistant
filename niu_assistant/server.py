"""The MCP server: the pinned docs index as two tools, over stdio.

The stdio transport is JSON-RPC 2.0 in newline-delimited JSON, which the
standard library covers, so this server has no dependency to install and
the plugin starts without building anything.
"""

from __future__ import annotations

import io
import json
import sys
from typing import Any, TextIO

from niu_assistant import index

try:
    from niu_assistant import __version__ as VERSION
except ImportError:  # running from a checkout, not an installed package
    VERSION = "0.0.0"

# Protocol versions this server speaks, newest first.
PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")

INSTRUCTIONS = (
    "Public docs from the Neuroinformatics Unit and the projects it "
    "maintains: the NIU how-to guides (the SWC HPC cluster, SSH, SLURM, "
    "SLEAP on the cluster, ceph, cookiecutter, licensing, data sharing, GIN, "
    "electrophysiology), movement, BrainGlobe, photon-mosaic, datashuttle "
    "and NeuroBlueprint. Use "
    "find_docs to see which pages fit a question, read_doc to read one, and "
    "give the page's link with the answer. If no page covers the question, "
    "say so rather than guessing. Use these docs even when a question "
    "doesn't name SWC, such as a general SLURM, GPU, SSH, ceph or "
    "Jupyter-on-a-cluster question: the SWC setup differs from the generic "
    "answer."
)
FIND_DOCS = (
    "List the pages that match a question, best match first: id, source, "
    "title, a one-line summary and a link. An empty query lists every page."
)
READ_DOC = "Return one page in full, by the id find_docs gave."

TOOLS: list[dict[str, Any]] = [
    {
        "name": "find_docs",
        "description": FIND_DOCS,
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "default": "",
                    "description": "The question's key words.",
                }
            },
        },
    },
    {
        "name": "read_doc",
        "description": READ_DOC,
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "A page id from find_docs.",
                }
            },
            "required": ["id"],
        },
    },
]


class MethodNotFound(Exception):
    """A JSON-RPC method this server does not have."""


def call_tool(name: str, arguments: dict[str, Any]) -> Any:
    """One tool's return value, or ValueError for the client to see."""
    if name == "find_docs":
        return index.find_docs(str(arguments.get("query", "")))
    if name == "read_doc":
        page_id = arguments.get("id")
        if not isinstance(page_id, str):
            raise ValueError("read_doc needs an id from find_docs.")
        return index.read_doc(page_id)
    raise ValueError(f"No tool named {name!r}.")


def handle(method: str, params: dict[str, Any]) -> dict[str, Any]:
    """The result of one request, as the client should see it."""
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {
            "protocolVersion": (
                asked if asked in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]
            ),
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "niu", "version": VERSION},
            "instructions": INSTRUCTIONS,
        }
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        name = str(params.get("name", ""))
        arguments = params.get("arguments") or {}
        try:
            value = call_tool(name, arguments)
        except Exception as error:  # noqa: BLE001
            # A failed tool is a result the model can read and retry from,
            # not a protocol error.
            return {
                "content": [{"type": "text", "text": str(error)}],
                "isError": True,
            }
        text = value if isinstance(value, str) else json.dumps(value)
        return {"content": [{"type": "text", "text": text}]}
    if method == "ping":
        return {}
    raise MethodNotFound(method)


def _reply(request: dict[str, Any]) -> dict[str, Any]:
    """The response to one request that carries an id."""
    try:
        result = handle(
            str(request.get("method", "")), request.get("params") or {}
        )
    except MethodNotFound as error:
        return _error(request["id"], -32601, f"No method {error}.")
    except Exception as error:  # noqa: BLE001 - never kill the server
        return _error(request["id"], -32603, str(error))
    return {"jsonrpc": "2.0", "id": request["id"], "result": result}


def _error(id_: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "error": {"code": code, "message": message},
    }


def serve(stdin: TextIO, stdout: TextIO) -> None:
    """Read requests until the client closes stdin, answering each one."""
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            response = _error(None, -32700, "Parse error.")
        else:
            if not isinstance(request, dict) or "method" not in request:
                response = _error(None, -32600, "Invalid request.")
            elif "id" not in request:
                continue  # a notification: the client wants no answer
            else:
                response = _reply(request)
        stdout.write(json.dumps(response) + "\n")
        stdout.flush()


def main() -> None:
    # The protocol is UTF-8 and newline-delimited. Windows gives this process
    # the ANSI code page and rewrites "\n" as "\r\n", so a question with an
    # accent would arrive corrupted.
    for stream in (sys.stdin, sys.stdout):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", newline="\n")
    serve(sys.stdin, sys.stdout)


if __name__ == "__main__":
    main()
