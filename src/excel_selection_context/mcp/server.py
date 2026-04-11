from __future__ import annotations

from mcp.server.fastmcp import FastMCP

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


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()

