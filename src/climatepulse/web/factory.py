"""uvicorn entry point: ``uvicorn climatepulse.web.factory:app``.

With CP_ENV=test the clock is a controllable FakeClock (starting at real time) so the browser e2e can demonstrate stale detection.
"""

from datetime import UTC, datetime

from ..clock import FakeClock
from ..config import get_settings
from .app import create_app

_s = get_settings()
app = create_app(_s, FakeClock(datetime.now(UTC)) if _s.env == "test" else None)
