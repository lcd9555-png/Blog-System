from __future__ import annotations

from datetime import UTC, datetime, timedelta

from flask import current_app

from app.extensions import db
from app.models import RefreshToken, User
from app.services.audit_service import log_audit
from app.utils.security import create_token, decode_token, hash_password, needs_rehash, verify_password
from app.utils.validators import ValidationError, require_password, require_username


def _lock_expired(user: User) -> bool:
    if not user.lock_until:
        return False
    lock_until = user.lock_until
    if lock_until.tzinfo is None:
        lock_until = lock_until.replace(tzinfo=UTC)
    return lock_until < datetime.now(UTC)


def _reset_lock(user: User) -> None:
    user.login_fail_count = 0
    user.lock_until = None


def register_user(username: str, password: str, confirm_password: str) -> User:
    username = require_username(username)
    require_password(password)
    if password != confirm_password:
        raise ValidationError("两次密码输入不一致")
    if User.query.filter_by(username=username).first():
        raise ValidationError("该用户名已存在，请更换用户名")

    user = User(username=username, password=hash_password(password), role=0, status=0)
    db.session.add(user)
    db.session.commit()
    log_audit("user_register", result="success", actor_id=user.id, target_type="user", target_id=user.id)
    return user


def login_user(username: str, password: str, remember_me: bool) -> tuple[User, str, str | None]:
    user = User.query.filter_by(username=username).first()
    if not user:
        log_audit("user_login", result="fail", details={"username": username, "reason": "invalid_credentials"})
        raise ValidationError("账户或密码错误")

    if _lock_expired(user):
        _reset_lock(user)
        db.session.commit()

    if user.is_disabled:
        log_audit("user_login", result="fail", actor_id=user.id, target_type="user", target_id=user.id, details={"reason": "disabled"})
        raise PermissionError("账号已被禁用，请联系管理员")

    if user.lock_until:
        lock_until = user.lock_until.replace(tzinfo=UTC) if user.lock_until.tzinfo is None else user.lock_until
        if lock_until > datetime.now(UTC):
            raise PermissionError("登录失败次数过多，请10分钟后再试")

    if not verify_password(password, user.password):
        user.login_fail_count += 1
        if user.login_fail_count >= current_app.config["LOGIN_FAIL_THRESHOLD"]:
            user.lock_until = datetime.now(UTC) + timedelta(minutes=current_app.config["LOGIN_LOCK_MINUTES"])
            log_audit(
                "user_lock",
                result="success",
                actor_id=user.id,
                target_type="user",
                target_id=user.id,
                details={"lock_until": user.lock_until.isoformat()},
            )
        db.session.commit()
        log_audit("user_login", result="fail", actor_id=user.id, target_type="user", target_id=user.id, details={"reason": "invalid_credentials"})
        raise ValidationError("账户或密码错误")

    if needs_rehash(user.password):
        user.password = hash_password(password)

    _reset_lock(user)
    db.session.commit()

    access_token = create_token(
        token_type="access",
        subject=user.id,
        username=user.username,
        role=user.role,
        expires_delta=timedelta(minutes=current_app.config["ACCESS_TOKEN_MINUTES"]),
    )
    refresh_token = None
    if remember_me:
        refresh_token = create_token(
            token_type="refresh",
            subject=user.id,
            username=user.username,
            role=user.role,
            expires_delta=timedelta(days=current_app.config["REFRESH_TOKEN_DAYS"]),
        )
        payload = decode_token(refresh_token, expected_type="refresh")
        db.session.add(
            RefreshToken(
                token_id=payload["jti"],
                user_id=user.id,
                expires_at=datetime.fromtimestamp(payload["exp"], UTC),
            )
        )
        db.session.commit()

    log_audit("user_login", result="success", actor_id=user.id, target_type="user", target_id=user.id)
    return user, access_token, refresh_token


def rotate_refresh_token(raw_token: str) -> tuple[User, str, str]:
    payload = decode_token(raw_token, expected_type="refresh")
    refresh_record = RefreshToken.query.filter_by(token_id=payload["jti"], revoked=False).first()
    if not refresh_record:
        raise PermissionError("刷新令牌无效")
    if refresh_record.expires_at < datetime.now(UTC):
        raise PermissionError("刷新令牌已过期")

    user = db.session.get(User, payload["sub"])
    if not user or user.is_disabled:
        raise PermissionError("账号不可用")

    refresh_record.revoked = True
    access_token = create_token(
        token_type="access",
        subject=user.id,
        username=user.username,
        role=user.role,
        expires_delta=timedelta(minutes=current_app.config["ACCESS_TOKEN_MINUTES"]),
    )
    new_refresh_token = create_token(
        token_type="refresh",
        subject=user.id,
        username=user.username,
        role=user.role,
        expires_delta=timedelta(days=current_app.config["REFRESH_TOKEN_DAYS"]),
    )
    new_payload = decode_token(new_refresh_token, expected_type="refresh")
    db.session.add(
        RefreshToken(
            token_id=new_payload["jti"],
            user_id=user.id,
            expires_at=datetime.fromtimestamp(new_payload["exp"], UTC),
        )
    )
    db.session.commit()
    return user, access_token, new_refresh_token


def revoke_refresh_token(raw_token: str | None) -> None:
    if not raw_token:
        return
    try:
        payload = decode_token(raw_token, expected_type="refresh")
    except Exception:
        return
    refresh_record = RefreshToken.query.filter_by(token_id=payload["jti"], revoked=False).first()
    if refresh_record:
        refresh_record.revoked = True
        db.session.commit()


def change_password(user: User, old_password: str, new_password: str, confirm_new_password: str) -> None:
    if not verify_password(old_password, user.password):
        raise ValidationError("原密码错误")
    require_password(new_password)
    if new_password != confirm_new_password:
        raise ValidationError("两次密码输入不一致")
    if verify_password(new_password, user.password):
        raise ValidationError("新密码与原密码不能相同，请重新输入")

    user.password = hash_password(new_password)
    RefreshToken.query.filter_by(user_id=user.id, revoked=False).update({"revoked": True})
    db.session.commit()
    log_audit("user_change_password", result="success", actor_id=user.id, target_type="user", target_id=user.id)
