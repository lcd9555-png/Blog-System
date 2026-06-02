from __future__ import annotations

import logging
from pathlib import Path

from flask import Flask, send_from_directory

from app.api.admin import admin_api
from app.api.public import public_api
from app.api.user import user_api
from app.config import Config
from app.extensions import db
from app.middleware.request_context import register_request_hooks
from app.models import Category, User
from app.pages import pages
from app.utils.security import hash_password


def _configure_logging(app: Flask) -> None:
    log_dir = Path(app.instance_path) / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "blog.log"

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s"
    )
    handler = logging.FileHandler(log_file, encoding="utf-8")
    handler.setFormatter(formatter)
    handler.setLevel(logging.INFO)

    app.logger.setLevel(logging.INFO)
    app.logger.handlers.clear()
    app.logger.addHandler(handler)


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder=str(Path(__file__).resolve().parent.parent / "templates"),
        static_folder=str(Path(__file__).resolve().parent.parent / "static"),
        static_url_path="/static",
    )
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    # 配置上传目录
    upload_folder = Path(app.instance_path) / "uploads" / "avatars"
    upload_folder.mkdir(parents=True, exist_ok=True)
    app.config["UPLOAD_FOLDER"] = str(upload_folder)
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2MB

    db.init_app(app)
    _configure_logging(app)
    register_request_hooks(app)

    app.register_blueprint(public_api)
    app.register_blueprint(user_api)
    app.register_blueprint(admin_api)
    app.register_blueprint(pages)

    # 上传文件访问路由
    @app.route("/uploads/avatars/<filename>")
    def serve_avatar(filename):
        """提供头像文件访问"""
        upload_folder = Path(app.instance_path) / "uploads" / "avatars"
        return send_from_directory(upload_folder, filename)

    with app.app_context():
        if app.config.get("AUTO_CREATE_DB", True):
            db.create_all()
            if not User.query.filter_by(role=1).first():
                admin = User(
                    username=app.config["ADMIN_USERNAME"],
                    password=hash_password(app.config["ADMIN_PASSWORD"]),
                    role=1,
                    status=0,
                )
                db.session.add(admin)
                db.session.commit()
            if not Category.query.first():
                db.session.add(Category(name=app.config["DEFAULT_CATEGORY"]))
                db.session.commit()

    return app
