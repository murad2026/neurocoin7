"""Flask application factory."""
import logging
import os

from flask import Flask
from flask_cors import CORS

from core.config import SECRET_KEY
from core.database import init_db


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates"),
        static_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), "static"),
    )
    app.secret_key = SECRET_KEY

    CORS(app)

    # Init DB tables
    init_db()

    # Register blueprints
    from web.public import bp as public_bp
    from web.admin import bp as admin_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp)

    # Mount existing Flask API under /api/v1
    try:
        from app.app import app as legacy_app  # type: ignore
        # Proxy key routes rather than mounting entire app to avoid conflicts
    except Exception as e:
        logging.warning("Legacy app not mounted: %s", e)

    return app
