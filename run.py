"""Launch the Streamlit dashboard from the project root."""

from __future__ import annotations

import sys

from streamlit.web import cli as stcli


def main() -> None:
    """Run ``streamlit run dashboard/app.py`` with any extra CLI arguments."""
    args = sys.argv[1:]
    if not any(arg.startswith("--server.address") for arg in args):
        args = ["--server.address", "127.0.0.1", *args]
    sys.argv = ["streamlit", "run", "dashboard/app.py", *args]
    raise SystemExit(stcli.main())


if __name__ == "__main__":
    main()
