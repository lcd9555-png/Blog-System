from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


def utcnow() -> datetime:
    return datetime.now(UTC)


class User(db.Model):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(db.String(20), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(db.String(255), nullable=False)
    role: Mapped[int] = mapped_column(db.Integer, nullable=False, default=0)
    status: Mapped[int] = mapped_column(db.Integer, nullable=False, default=0)
    login_fail_count: Mapped[int] = mapped_column(db.Integer, nullable=False, default=0)
    lock_until: Mapped[datetime | None] = mapped_column(db.DateTime(timezone=True))
    avatar_url: Mapped[str | None] = mapped_column(db.String(255))
    avatar_updated_at: Mapped[datetime | None] = mapped_column(db.DateTime(timezone=True))
    create_time: Mapped[datetime] = mapped_column(
        db.DateTime(timezone=True), nullable=False, default=utcnow
    )

    articles: Mapped[list["Article"]] = relationship(back_populates="author")
    comments: Mapped[list["Comment"]] = relationship(back_populates="author", foreign_keys="[Comment.user_id]")
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(back_populates="user")

    @property
    def is_admin(self) -> bool:
        return self.role == 1

    @property
    def is_disabled(self) -> bool:
        return self.status == 1


class Category(db.Model):
    __tablename__ = "category"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(db.String(10), unique=True, nullable=False)
    create_time: Mapped[datetime] = mapped_column(
        db.DateTime(timezone=True), nullable=False, default=utcnow
    )

    articles: Mapped[list["Article"]] = relationship(back_populates="category")


class Article(db.Model):
    __tablename__ = "article"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(db.String(50), nullable=False)
    content: Mapped[str] = mapped_column(db.Text, nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("category.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    like_count: Mapped[int] = mapped_column(db.Integer, nullable=False, default=0)
    favorite_count: Mapped[int] = mapped_column(db.Integer, nullable=False, default=0)
    create_time: Mapped[datetime] = mapped_column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )
    update_time: Mapped[datetime | None] = mapped_column(db.DateTime(timezone=True))

    category: Mapped["Category"] = relationship(back_populates="articles")
    author: Mapped["User"] = relationship(back_populates="articles")
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="article", cascade="all, delete-orphan"
    )


class Comment(db.Model):
    __tablename__ = "comment"

    id: Mapped[int] = mapped_column(primary_key=True)
    content: Mapped[str] = mapped_column(db.String(500), nullable=False)
    article_id: Mapped[int] = mapped_column(ForeignKey("article.id"), nullable=False)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("user.id"), nullable=True)  # 支持匿名评论
    anonymous_name: Mapped[str | None] = mapped_column(db.String(20), nullable=True)  # 匿名用户名
    like_count: Mapped[int] = mapped_column(db.Integer, nullable=False, default=0)
    status: Mapped[int] = mapped_column(db.Integer, nullable=False, default=1)  # 0=待审核, 1=已通过, 2=已拒绝
    reviewed_at: Mapped[datetime | None] = mapped_column(db.DateTime(timezone=True))
    reviewed_by: Mapped[int | None] = mapped_column(db.Integer)
    create_time: Mapped[datetime] = mapped_column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )

    article: Mapped["Article"] = relationship(back_populates="comments")
    author: Mapped["User | None"] = relationship(back_populates="comments")


class RefreshToken(db.Model):
    __tablename__ = "refresh_token"
    __table_args__ = (UniqueConstraint("token_id", name="uq_refresh_token_token_id"),)

    id: Mapped[int] = mapped_column(db.Integer, primary_key=True)
    token_id: Mapped[str] = mapped_column(db.String(36), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(db.DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        db.DateTime(timezone=True), nullable=False, default=utcnow
    )
    revoked: Mapped[bool] = mapped_column(db.Boolean, nullable=False, default=False)

    user: Mapped["User"] = relationship(back_populates="refresh_tokens")


class AuditLog(db.Model):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(db.Integer, primary_key=True)
    event_type: Mapped[str] = mapped_column(db.String(50), nullable=False, index=True)
    actor_id: Mapped[int | None] = mapped_column(db.Integer, index=True)
    target_type: Mapped[str | None] = mapped_column(db.String(50))
    target_id: Mapped[int | None] = mapped_column(db.Integer)
    result: Mapped[str] = mapped_column(db.String(20), nullable=False)
    ip: Mapped[str | None] = mapped_column(db.String(45))
    trace_id: Mapped[str | None] = mapped_column(db.String(36))
    details: Mapped[str | None] = mapped_column(db.Text)
    created_at: Mapped[datetime] = mapped_column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )


class LikeRecord(db.Model):
    """点赞记录表"""
    __tablename__ = "like_record"
    __table_args__ = (
        UniqueConstraint("user_id", "target_type", "target_id", name="uq_like_user_target"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(db.String(20), nullable=False)  # 'article' | 'comment'
    target_id: Mapped[int] = mapped_column(db.Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        db.DateTime(timezone=True), nullable=False, default=utcnow
    )

    @staticmethod
    def get_target_model(target_type: str):
        """获取目标类型对应的模型"""
        if target_type == "article":
            return Article
        elif target_type == "comment":
            return Comment
        return None


class FavoriteRecord(db.Model):
    """收藏记录表"""
    __tablename__ = "favorite_record"
    __table_args__ = (
        UniqueConstraint("user_id", "target_type", "target_id", name="uq_favorite_user_target"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(db.String(20), nullable=False)  # 'article'
    target_id: Mapped[int] = mapped_column(db.Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        db.DateTime(timezone=True), nullable=False, default=utcnow
    )

    @staticmethod
    def get_target_model(target_type: str):
        """获取目标类型对应的模型"""
        if target_type == "article":
            return Article
        return None


class SensitiveWord(db.Model):
    """敏感词表"""
    __tablename__ = "sensitive_word"

    id: Mapped[int] = mapped_column(primary_key=True)
    word: Mapped[str] = mapped_column(db.String(50), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(db.String(20), nullable=False)  # political, spam, abuse, etc.
    created_at: Mapped[datetime] = mapped_column(
        db.DateTime(timezone=True), nullable=False, default=utcnow
    )
    created_by: Mapped[int | None] = mapped_column(db.Integer)
