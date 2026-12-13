"""Launch the Streamlit dashboard from the project root."""

from __future__ import annotations

import sys

from streamlit.web import cli as stcli


def main() -> None:
    """Run ``streamlit run dashboard/app.py`` with any extra CLI arguments."""
    sys.argv = ["streamlit", "run", "dashboard/app.py", *sys.argv[1:]]
    raise SystemExit(stcli.main())


if __name__ == "__main__":
    main()
