"""uvicorn entry point: ``uvicorn climatepulse.web.factory:app``."""

from .app import create_app

app = create_app()
