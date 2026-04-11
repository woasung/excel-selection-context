from __future__ import annotations

import sys

from excel_selection_context.daemon.app import main


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
