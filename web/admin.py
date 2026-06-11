"""Admin panel blueprint — protected by basic auth."""
import functools

from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from core.stats import get_admin_stats
from core.config import ADMIN_USERNAME, ADMIN_PASSWORD
from core.database import db_session, User, Subscription, Signal, ModelStats
from datetime import datetime, timezone

bp = Blueprint("admin", __name__, url_prefix="/admin")


def _login_required(f):
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin.login"))
        return f(*args, **kwargs)
    return wrapper


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if (request.form.get("username") == ADMIN_USERNAME and
                request.form.get("password") == ADMIN_PASSWORD):
            session["admin_logged_in"] = True
            return redirect(url_for("admin.dashboard"))
        flash("Неверные учётные данные", "danger")
    return render_template("admin/login.html")


@bp.route("/logout")
def logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("admin.login"))


@bp.route("/")
@_login_required
def dashboard():
    stats = get_admin_stats()
    return render_template("admin/dashboard.html", stats=stats)


@bp.route("/signals")
@_login_required
def signals():
    stats = get_admin_stats()
    return render_template("admin/signals.html", signals=stats["signals"])


@bp.route("/models")
@_login_required
def models():
    stats = get_admin_stats()
    return render_template("admin/models.html", model_stats=stats["model_stats"])


@bp.route("/users")
@_login_required
def users():
    stats = get_admin_stats()
    return render_template("admin/users.html", users=stats["users"])


@bp.route("/retrain/<symbol>", methods=["POST"])
@_login_required
def trigger_retrain(symbol):
    """Manually trigger model retrain for a symbol."""
    try:
        from core.ml_trainer import _do_retrain
        _do_retrain(symbol)
        flash(f"Модель {symbol} переобучена", "success")
    except Exception as e:
        flash(f"Ошибка переобучения {symbol}: {e}", "danger")
    return redirect(url_for("admin.models"))


@bp.route("/api/stats")
@_login_required
def api_stats():
    return jsonify(get_admin_stats())


@bp.route("/users/<int:user_id>/plan", methods=["POST"])
@_login_required
def change_user_plan(user_id):
    plan = request.form.get("plan", "FREE")
    with db_session() as sess:
        sub = sess.query(Subscription).filter_by(user_id=user_id).first()
        if sub:
            sub.plan = plan
        else:
            sess.add(Subscription(user_id=user_id, plan=plan))
    flash(f"Plan updated to {plan}", "success")
    return redirect(url_for("admin.users"))
