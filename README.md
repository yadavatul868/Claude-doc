# GitHub MCP HTTP Proxy

A minimal stdio-to-HTTP MCP (Model Context Protocol) proxy that forwards messages from Claude Desktop (or any MCP host using STDIO) to the official remote GitHub MCP Server at `https://api.githubcopilot.com/mcp/`.

## Features

- **STDIO to HTTP Bridge**: Connects Claude Desktop's STDIO-based MCP to GitHub's HTTP-based MCP endpoint
- **Authentication**: Automatically loads GitHub Personal Access Token from `.env` file
- **SSE Parsing**: Correctly handles Server-Sent Events (SSE) responses from GitHub MCP server
- **Error Handling**: Gracefully handles parse errors, HTTP errors, and network issues
- **Environment Flexible**: Works with system Python or virtual environment

## Prerequisites

- Python 3.7+
- [python-dotenv](https://pypi.org/project/python-dotenv/) (for loading `.env` file)
- GitHub Personal Access Token with appropriate scopes (see [Scope Requirements](#scope-requirements))

## Installation

1. **Clone or download this repository**
2. **Create a virtual environment (optional but recommended)**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install python-dotenv
   ```
3. **Install dependencies** (if using venv as above):
   ```bash
   pip install python-dotenv
   ```
   > Note: The provided `venv` directory already includes `python-dotenv`.

## Configuration

### 1. Set up your GitHub Token

Create a `.env` file in the project root with:
```
GITHUB_PERSONAL_ACCESS_TOKEN=ghp_your_token_here
```

> **Important**: Never commit `.env` to version control. The provided `.gitignore` already excludes it.

### 2. Configure Claude Desktop

Add the proxy as an MCP server in Claude Desktop:

1. Open Claude Desktop → Settings → MCP Servers
2. Click "Add New Server"
3. Configure:
   - **Name**: `GitHub MCP Proxy`
   - **Transport**: `STDIO`
   - **Command**: `/full/path/to/venv/bin/python` (or `python` if using system Python with dotenv)
   - **Arguments**: `/full/path/to/github_mcp_http_proxy.py`
   - **Env Variables**: *(leave empty - script reads `.env` automatically)*

Example using the venv in this directory:
- Command: `/Users/archana/Documents/Claude-doc/venv/bin/python`
- Arguments: `/Users/archana/Documents/Claude-doc/github_mcp_http_proxy.py`

4. Save and restart Claude Desktop.

## Usage

Once configured, you can use natural language in Claude Desktop to interact with GitHub, such as:

- "List my repositories"
- "Create a new private repo called `my-project`"
- "Create an issue in `username/repo` with title `Bug fix`"
- "List open pull requests in `username/repo`"
- "Create a pull request from branch `feature` to `main`"

The proxy will forward your requests to the GitHub MCP server and return the results.

## Scope Requirements

For basic repository operations (creating repos, branching, committing, PRs), your GitHub PAT needs the `repo` scope.

To generate a token with correct scopes:
1. Go to [GitHub Settings → Developer settings → Personal access tokens → Tokens (classic)](https://github.com/settings/tokens)
2. Generate new token (classic)
3. Scope selection: Check **`repo`**
4. (Optional) Add additional scopes like `workflow`, `notifications`, etc. if needed

## How It Works

1. Claude Desktop sends JSON-RPC messages via STDIO to the proxy script
2. The proxy forwards these messages as HTTP POST requests to `https://api.githubcopilot.com/mcp/`
3. The GitHub MCP server responds with Server-Sent Events (SSE)
4. The proxy parses the SSE response, extracts the `data:` lines (containing JSON-RPC messages)
5. The proxy writes clean JSON-RPC messages back to stdout for Claude Desktop

## Files

- `github_mcp_http_proxy.py` - The main proxy script
- `.env` - Contains your GitHub Personal Access Token (not tracked by Git)
- `.gitignore` - Excludes `.env`, `__pycache__`, `venv/`, etc.
- `venv/` - Pre-configured virtual environment with `python-dotenv`
- `README.md` - This file

## Troubleshooting

| Symptom | Likely Cause | Solution |
|---------|--------------|----------|
| `Warning: GITHUB_PERSONAL_ACCESS_TOKEN not set` | `.env` missing or malformed | Verify `.env` exists in project root with correct format |
| Upstream HTTP 400/401 errors | Invalid token, missing scopes, or missing `Accept` header | Check token validity, ensure `repo` scope, verify script sends `Accept: application/json, text/event-stream` |
| You see raw SSE lines (`event:`, `data:`) in Claude output | SSE parsing failed | Ensure you're using the latest version of the script with SSE parsing |
| Script exits immediately | Uncaught exception or missing dependency | Run manually: `/path/to/python github_mcp_http_proxy.py` to see error |
| No response / server fails to start | Wrong paths in Claude Desktop config | Double-check full paths to Python and script |

## Manual Testing

Test the proxy directly from terminal:
```bash
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"0.1.0"}}}' | \
/Users/archana/Documents/Claude-doc/venv/bin/python github_mcp_http_proxy.py
```
You should see a single-line JSON-RPC response (the initialize result).

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Based on the official [GitHub MCP Server](https://github.com/github/gh-mcp-server)
- Built for integration with [Claude Desktop](https://claude.ai/)