#!/usr/bin/env python3
"""
github_mcp_http_proxy.py

A minimal stdio‑to‑HTTP MCP proxy that forwards messages from Claude Desktop
(or any MCP host using STDIO) to the official remote GitHub MCP Server
at https://api.githubcopilot.com/mcp/ .

Usage:
    # Optionally create a .env file with GITHUB_PERSONAL_ACCESS_TOKEN=...
    python github_mcp_http_proxy.py

Then in Claude Desktop → Settings → MCP Servers → Add New Server:
    Transport: STDIO
    Command:   python
    Args:      /full/path/to/github_mcp_http_proxy.py
"""

import sys
import json
import os
import urllib.request
import urllib.error

# Try to load .env file (optional)
try:
    from dotenv import load_dotenv
    load_dotenv()  # loads from .env in current directory or parent dirs
except Exception:
    # dotenv not installed – ignore; env vars must be set externally
    pass

# ----------------------------------------------------------------------
# Configuration (read from environment)
# ----------------------------------------------------------------------
GITHUB_TOKEN = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN", "")
MCP_ENDPOINT = "https://api.githubcopilot.com/mcp/"

HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream"
}
if GITHUB_TOKEN:
    HEADERS["Authorization"] = f"Bearer {GITHUB_TOKEN}"
else:
    sys.stderr.write(
        "⚠️  Warning: GITHUB_PERSONAL_ACCESS_TOKEN not set – "
        "the remote MCP server will likely reject the request.\n"
    )

# ----------------------------------------------------------------------
# Helper: send a JSON‑RPC message upstream and return the raw response bytes
# ----------------------------------------------------------------------
def upstream_post(payload: dict) -> bytes:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        MCP_ENDPOINT,
        data=data,
        headers=HEADERS,
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return resp.read()

# ----------------------------------------------------------------------
# Main loop: read line‑delimited JSON‑RPC from stdin, proxy, write to stdout
# ----------------------------------------------------------------------
def main() -> None:
    while True:
        line = sys.stdin.readline()
        if not line:               # EOF (Claude Desktop closed the pipe)
            break
        line = line.strip()
        if not line:
            continue                # skip empty lines

        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            # Forward a parse error as an MCP error response
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32700,
                    "message": f"Parse error: {exc}",
                },
            }
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()
            continue

        # Preserve the original id (could be None for notifications)
        msg_id = msg.get("id")

        try:
            resp_bytes = upstream_post(msg)
            # Parse SSE response to extract JSON-RPC message(s)
            try:
                text = resp_bytes.decode("utf-8")
                for line in text.splitlines():
                    if line.startswith("data: "):
                        data = line[6:]
                        # Write the data as a JSON-RPC message line
                        sys.stdout.write(data + "\n")
                        sys.stdout.flush()
            except Exception as e:
                sys.stderr.write(f"Failed to parse SSE response: {e}\n")
                # Fallback: write raw response (may not be correct)
                sys.stdout.write(resp_bytes.decode("utf-8") + "\n")
                sys.stdout.flush()
        except urllib.error.HTTPError as e:
            # Upstream returned an HTTP error → turn it into an MCP error
            body = e.read().decode("utf-8", errors="replace")
            err = {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {
                    "code": -32603,
                    "message": f"Upstream HTTP {e.code}: {body}",
                },
            }
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()
        except Exception as e:  # network problems, etc.
            err = {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {
                    "code": -32603,
                    "message": f"Upstream error: {e}",
                },
            }
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.stderr.write("\n👋 Interrupted by user\n")
        sys.exit(0)