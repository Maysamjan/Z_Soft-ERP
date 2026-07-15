"""Application entry point.

Launches the PyQt6 desktop UI. If setup has not run, the first-run wizard is
shown; otherwise the login screen and main window appear. The GUI is imported
lazily so the core package remains importable (and fully testable) on headless
systems without a display or Qt platform plugins.
"""

from __future__ import annotations

import logging
import sys

from zenith.app.bootstrap import bootstrap
from zenith.app.paths import get_app_paths
from zenith.core.config import configure_logging

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    paths = get_app_paths().ensure()
    configure_logging(paths.logs)

    try:
        from zenith.ui.application import run_gui
    except Exception as exc:  # pragma: no cover - depends on Qt/display availability
        logger.error("GUI could not be started: %s", exc)
        print(
            "Zenith Business ERP requires a graphical desktop to run its UI.\n"
            "On this environment the Qt platform is unavailable.\n"
            f"Reason: {exc}",
            file=sys.stderr,
        )
        return 2

    context = bootstrap(paths)
    return run_gui(context, paths)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
