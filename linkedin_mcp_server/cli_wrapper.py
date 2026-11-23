"""CLI wrapper that handles tool interception before delegating to the module."""

import os
import sys


def main() -> None:
    """Handle tool interception or delegate to MCP server mode."""
    if len(sys.argv) > 1 and sys.argv[1] in {"update", "upgrade"}:
        from linkedin_mcp_server.updater import run_update

        raise SystemExit(
            run_update(sys.argv[2:], application="linkedin-lyr", package="linkedin-lyr")
        )

    # Source BrowseFleet/Obscura env files BEFORE any backend decision.
    # Without this, LINKEDIN_BROWSER_BACKEND=browsefleet in ~/.linkedin-lyr/bf.env
    # is invisible to should_use_browsefleet() in direct-tool mode, and every
    # invocation falls back to Obscura — which wedges on a headless VPS.
    from linkedin_mcp_server.common_utils import load_proxy_env

    load_proxy_env()

    # ── Direct tool invocation: linkedin-lyr <tool_name> [args...] ──────
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        # Set environment variable early before any imports
        os.environ["LINKEDIN_MCP_TOOL_MODE"] = "1"

        # Import only what we need for early interception
        from linkedin_mcp_server.tool_registry import TOOLS, axi_error, run_tool_direct

        tool_name = sys.argv[1]
        tool_names = [t[0] for t in TOOLS]
        if tool_name in tool_names:
            # Filter out CLI-only flags, keep tool args
            use_json = "--json" in sys.argv
            remaining = [a for a in sys.argv[2:] if a != "--json"]
            run_tool_direct(tool_name, remaining, use_json=use_json)
            sys.exit(0)
        # Looks like a tool name but doesn't match — fail early with valid list
        axi_error(
            f"Unknown tool: '{tool_name}'",
            f"Valid tools: {', '.join(tool_names)}",
        )

    # MCP server mode - delegate to cli_main
    from linkedin_mcp_server.cli_main import main as cli_main

    cli_main()


if __name__ == "__main__":
    main()
