from __future__ import annotations

from flask import jsonify


def success(message: str = "操作成功", data: object | None = None, code: int = 200):
    return jsonify({"code": code, "message": message, "data": data or {}}), code


def failure(message: str, code: int):
    return jsonify({"code": code, "message": message, "data": {}}), code
