"""Public-facing blueprint: accuracy stats page."""
from flask import Blueprint, render_template, jsonify
from core.stats import get_public_stats

bp = Blueprint("public", __name__)


@bp.route("/")
def index():
    stats = get_public_stats()
    return render_template("public/index.html", stats=stats)


@bp.route("/stats")
def stats_page():
    stats = get_public_stats()
    return render_template("public/stats.html", stats=stats)


@bp.route("/api/public/stats")
def stats_api():
    return jsonify(get_public_stats())
