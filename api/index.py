"""One Python function behind the static Next.js export."""

from app.cloud import install
from app.main import app

install(app)
