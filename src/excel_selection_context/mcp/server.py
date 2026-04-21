from __future__ import annotations

import argparse
import sys

from mcp.server.fastmcp import FastMCP

from ..version import current_app_version
from .daemon_client import get_active_selection as fetch_active_selection

mcp = FastMCP("Excel Selection Context MCP")


@mcp.tool()
def get_active_selection(
    include_values: bool = True,
    include_formulas: bool = False,
    max_cells: int = 5000,
) -> dict:
    """Return the current or last-seen Excel selection context for Codex routing."""
    response = fetch_active_selection(
        include_values=include_values,
        include_formulas=include_formulas,
        max_cells=max_cells,
    )
    return response.model_dump(mode="json")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="excel-selection-context-mcp",
        description="MCP server exposing Excel selection context for Codex.",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Show the MCP server version and exit.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args, _unknown = build_arg_parser().parse_known_args(argv)
    if args.version:
        print(f"excel-selection-context-mcp {current_app_version()}")
        return 0

    mcp.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
