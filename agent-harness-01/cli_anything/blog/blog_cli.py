"""Main CLI entry point for Blog System."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import click

from cli_anything.blog.core import (
    BlogClient,
    ProjectConfig,
    find_project_root,
    load_project_config,
    load_session,
    clear_session,
    format_success,
    format_error,
    format_article_human,
    format_category_human,
    format_comment_human,
    format_user_human,
    format_pagination_human,
    format_like_status,
)


pass_client = click.make_pass_decorator(BlogClient, ensure=True)


def get_client(ctx: click.Context) -> BlogClient:
    """Get BlogClient instance."""
    project_path = find_project_root(Path.cwd())
    if not project_path:
        # Use current directory as project
        project_path = Path.cwd()
    config = load_project_config(project_path)
    return BlogClient(config)


@click.group(invoke_without_command=True)
@click.option("--json", "json_mode", is_flag=True, help="Output in JSON format")
@click.option("--project", "project_path", type=click.Path(exists=True), help="Project directory")
@click.pass_context
def cli(ctx: click.Context, json_mode: bool, project_path: str):
    """CLI Anything - Blog System harness."""
    ctx.ensure_object(dict)
    ctx.obj["json_mode"] = json_mode

    if project_path:
        config = load_project_config(Path(project_path))
    else:
        p = find_project_root(Path.cwd()) or Path.cwd()
        config = load_project_config(p)

    ctx.obj["client"] = BlogClient(config)

    if ctx.invoked_subcommand is None:
        # No subcommand, show help
        click.echo(ctx.get_help())


# ============ User Commands ============

@cli.group("user")
@click.pass_context
def user_group(ctx: click.Context):
    """User management commands."""
    pass


@user_group.command("register")
@click.argument("username")
@click.argument("password")
@click.argument("confirm_password")
@click.pass_context
def user_register(ctx: click.Context, username: str, password: str, confirm_password: str):
    """Register a new user."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.register(username, password, confirm_password)
    if success:
        click.echo(format_success(body.get("message", "Registration successful"), json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Registration failed"), json_mode=json_mode))


@user_group.command("login")
@click.argument("username")
@click.argument("password")
@click.option("--remember", is_flag=True, help="Remember me (longer session)")
@click.pass_context
def user_login(ctx: click.Context, username: str, password: str, remember: bool):
    """Login as a user."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.login(username, password, remember)
    if success:
        data = body.get("data", {})
        role_str = "admin" if data.get("role") == 1 else "user"
        msg = f"Logged in as {username} (role: {role_str})"
        click.echo(format_success(msg, data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Login failed"), json_mode=json_mode))


@user_group.command("logout")
@click.pass_context
def user_logout(ctx: click.Context):
    """Logout current user."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.logout()
    if success:
        click.echo(format_success("Logged out", json_mode=json_mode))
    else:
        click.echo(format_success("Logged out (session cleared)", json_mode=json_mode))


@user_group.command("info")
@click.pass_context
def user_info(ctx: click.Context):
    """Show current user info."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.get_user_info()
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "User info"), data, json_mode=True))
        else:
            click.echo(format_user_human(data))
    else:
        click.echo(format_error(body.get("message", "Not authenticated"), json_mode=json_mode))


@user_group.command("change-password")
@click.argument("old_password")
@click.argument("new_password")
@click.argument("confirm_new_password")
@click.pass_context
def user_change_password(ctx: click.Context, old_password: str, new_password: str, confirm_new_password: str):
    """Change password."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.change_password(old_password, new_password, confirm_new_password)
    if success:
        click.echo(format_success(body.get("message", "Password changed"), json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@user_group.command("articles")
@click.option("--page", default=1, help="Page number")
@click.option("--size", "page_size", default=10, help="Page size")
@click.pass_context
def user_articles(ctx: click.Context, page: int, page_size: int):
    """List your articles."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.get_user_articles(page, page_size)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Your articles"), data, json_mode=True))
        else:
            click.echo(format_pagination_human(data, format_article_human, "Your Articles"))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@user_group.command("comments")
@click.option("--page", default=1, help="Page number")
@click.option("--size", "page_size", default=10, help="Page size")
@click.pass_context
def user_comments(ctx: click.Context, page: int, page_size: int):
    """List your comments."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.get_user_comments(page, page_size)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Your comments"), data, json_mode=True))
        else:
            def format_user_comment(c):
                return f"Comment #{c.get('id')}: \"{c.get('content')[:50]}...\" (Article: {c.get('article_title')})"
            click.echo(format_pagination_human(data, format_user_comment, "Your Comments"))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


# ============ Article Commands ============

@cli.group("article")
@click.pass_context
def article_group(ctx: click.Context):
    """Article commands."""
    pass


@article_group.command("list")
@click.option("--category", "category_id", type=int, help="Filter by category ID")
@click.option("--keyword", help="Search keyword")
@click.option("--page", default=1, help="Page number")
@click.option("--size", "page_size", default=10, help="Page size")
@click.pass_context
def article_list(ctx: click.Context, category_id: int, keyword: str, page: int, page_size: int):
    """List articles."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.list_articles(page, page_size, category_id, keyword)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Articles"), data, json_mode=True))
        else:
            click.echo(format_pagination_human(data, format_article_human, "Articles"))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@article_group.command("detail")
@click.argument("article_id", type=int)
@click.pass_context
def article_detail(ctx: click.Context, article_id: int):
    """Show article details."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.get_article(article_id)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Article"), data, json_mode=True))
        else:
            click.echo(format_article_human(data, truncate=200))
    else:
        click.echo(format_error(body.get("message", "Not found"), json_mode=json_mode))


@article_group.command("publish")
@click.argument("title")
@click.argument("content")
@click.option("--category", "category_id", type=int, required=True, help="Category ID")
@click.pass_context
def article_publish(ctx: click.Context, title: str, content: str, category_id: int):
    """Publish a new article."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.publish_article(title, content, category_id)
    if success:
        data = body.get("data", {})
        click.echo(format_success("Article published", data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@article_group.command("edit")
@click.argument("article_id", type=int)
@click.argument("title")
@click.argument("content")
@click.option("--category", "category_id", type=int, required=True, help="Category ID")
@click.pass_context
def article_edit(ctx: click.Context, article_id: int, title: str, content: str, category_id: int):
    """Edit an article."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.edit_article(article_id, title, content, category_id)
    if success:
        data = body.get("data", {})
        click.echo(format_success("Article updated", data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@article_group.command("delete")
@click.argument("article_id", type=int)
@click.pass_context
def article_delete(ctx: click.Context, article_id: int):
    """Delete an article."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.delete_article(article_id)
    if success:
        click.echo(format_success("Article deleted", json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


# ============ Category Commands ============

@cli.group("category")
@click.pass_context
def category_group(ctx: click.Context):
    """Category commands."""
    pass


@category_group.command("list")
@click.pass_context
def category_list(ctx: click.Context):
    """List categories."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.list_categories()
    if success:
        data = body.get("data", [])
        if json_mode:
            click.echo(format_success(body.get("message", "Categories"), {"list": data}, json_mode=True))
        else:
            for cat in data:
                click.echo(format_category_human(cat))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@category_group.command("create")
@click.argument("name")
@click.pass_context
def category_create(ctx: click.Context, name: str):
    """Create a category (admin only)."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.create_category(name)
    if success:
        data = body.get("data", {})
        click.echo(format_success("Category created", data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@category_group.command("edit")
@click.argument("category_id", type=int)
@click.argument("name")
@click.pass_context
def category_edit(ctx: click.Context, category_id: int, name: str):
    """Edit a category (admin only)."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.edit_category(category_id, name)
    if success:
        data = body.get("data", {})
        click.echo(format_success("Category updated", data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@category_group.command("delete")
@click.argument("category_id", type=int)
@click.pass_context
def category_delete(ctx: click.Context, category_id: int):
    """Delete a category (admin only)."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.delete_category(category_id)
    if success:
        click.echo(format_success("Category deleted", json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


# ============ Comment Commands ============

@cli.group("comment")
@click.pass_context
def comment_group(ctx: click.Context):
    """Comment commands."""
    pass


@comment_group.command("list")
@click.argument("article_id", type=int)
@click.option("--page", default=1, help="Page number")
@click.option("--size", "page_size", default=10, help="Page size")
@click.pass_context
def comment_list(ctx: click.Context, article_id: int, page: int, page_size: int):
    """List comments for an article."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.list_comments(article_id, page, page_size)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Comments"), data, json_mode=True))
        else:
            click.echo(format_pagination_human(data, format_comment_human, "Comments"))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@comment_group.command("publish")
@click.argument("article_id", type=int)
@click.argument("content")
@click.option("--anonymous-name", help="Name for anonymous comment")
@click.pass_context
def comment_publish(ctx: click.Context, article_id: int, content: str, anonymous_name: str):
    """Publish a comment."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.publish_comment(article_id, content, anonymous_name)
    if success:
        data = body.get("data", {})
        pending = data.get("pending", False)
        msg = "Comment submitted for review" if pending else "Comment published"
        click.echo(format_success(msg, data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@comment_group.command("delete")
@click.argument("comment_id", type=int)
@click.pass_context
def comment_delete(ctx: click.Context, comment_id: int):
    """Delete a comment."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.delete_comment(comment_id)
    if success:
        click.echo(format_success("Comment deleted", json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


# ============ Like Commands ============

@cli.group("like")
@click.pass_context
def like_group(ctx: click.Context):
    """Like commands."""
    pass


@like_group.command("toggle")
@click.argument("target_type")  # article or comment
@click.argument("target_id", type=int)
@click.pass_context
def like_toggle(ctx: click.Context, target_type: str, target_id: int):
    """Toggle like on article or comment."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.toggle_like(target_type, target_id)
    if success:
        data = body.get("data", {})
        state = "liked" if data.get("liked") else "unliked"
        click.echo(format_success(f"{state} ({data.get('count')} total)", data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@like_group.command("status")
@click.argument("target_type")
@click.argument("target_id", type=int)
@click.pass_context
def like_status(ctx: click.Context, target_type: str, target_id: int):
    """Get like status."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.get_like_status(target_type, target_id)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Like status"), data, json_mode=True))
        else:
            click.echo(format_like_status(data))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@like_group.command("batch")
@click.argument("target_type")
@click.argument("target_ids", type=str)  # comma-separated
@click.pass_context
def like_batch(ctx: click.Context, target_type: str, target_ids: str):
    """Batch get like status."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    ids = [int(x) for x in target_ids.split(",")]
    success, body = client.get_like_batch(target_type, ids)
    if success:
        data = body.get("data", {})
        click.echo(format_success("Like status batch", data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


# ============ Favorite Commands ============

@cli.group("favorite")
@click.pass_context
def favorite_group(ctx: click.Context):
    """Favorite commands."""
    pass


@favorite_group.command("toggle")
@click.argument("article_id", type=int)
@click.pass_context
def favorite_toggle(ctx: click.Context, article_id: int):
    """Toggle favorite on article."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.toggle_favorite(article_id)
    if success:
        data = body.get("data", {})
        state = "favorited" if data.get("favorited") else "unfavorited"
        click.echo(format_success(f"{state} ({data.get('count')} total)", data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@favorite_group.command("status")
@click.argument("article_id", type=int)
@click.pass_context
def favorite_status(ctx: click.Context, article_id: int):
    """Get favorite status."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.get_favorite_status(article_id)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Favorite status"), data, json_mode=True))
        else:
            click.echo(format_like_status(data))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@favorite_group.command("batch")
@click.argument("article_ids", type=str)  # comma-separated
@click.pass_context
def favorite_batch(ctx: click.Context, article_ids: str):
    """Batch get favorite status."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    ids = [int(x) for x in article_ids.split(",")]
    success, body = client.get_favorite_batch(ids)
    if success:
        data = body.get("data", {})
        click.echo(format_success("Favorite status batch", data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@favorite_group.command("my")
@click.option("--page", default=1, help="Page number")
@click.option("--size", "page_size", default=10, help="Page size")
@click.pass_context
def favorite_my(ctx: click.Context, page: int, page_size: int):
    """List your favorites."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.get_my_favorites(page, page_size)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Your favorites"), data, json_mode=True))
        else:
            click.echo(format_pagination_human(data, format_article_human, "Your Favorites"))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


# ============ Admin Commands ============

@cli.group("admin")
@click.pass_context
def admin_group(ctx: click.Context):
    """Admin commands."""
    pass


@admin_group.command("dashboard")
@click.pass_context
def admin_dashboard(ctx: click.Context):
    """Show admin dashboard stats."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.admin_dashboard()
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Dashboard"), data, json_mode=True))
        else:
            click.echo("Dashboard Stats:")
            click.echo(f"  Users: {data.get('user_count', 0)}")
            click.echo(f"  Articles: {data.get('article_count', 0)}")
            click.echo(f"  Categories: {data.get('category_count', 0)}")
            click.echo(f"  Comments: {data.get('comment_count', 0)}")
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@admin_group.group("user")
@click.pass_context
def admin_user_group(ctx: click.Context):
    """Admin user management."""
    pass


@admin_user_group.command("list")
@click.option("--keyword", help="Search keyword")
@click.option("--page", default=1, help="Page number")
@click.option("--size", "page_size", default=10, help="Page size")
@click.pass_context
def admin_user_list(ctx: click.Context, keyword: str, page: int, page_size: int):
    """List users."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.admin_list_users(page, page_size, keyword)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Users"), data, json_mode=True))
        else:
            click.echo(format_pagination_human(data, format_user_human, "Users"))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@admin_user_group.command("disable")
@click.argument("user_id", type=int)
@click.pass_context
def admin_user_disable(ctx: click.Context, user_id: int):
    """Disable a user."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.admin_disable_user(user_id)
    if success:
        click.echo(format_success("User disabled", json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@admin_group.command("articles")
@click.option("--keyword", help="Search keyword")
@click.option("--page", default=1, help="Page number")
@click.option("--size", "page_size", default=10, help="Page size")
@click.pass_context
def admin_articles(ctx: click.Context, keyword: str, page: int, page_size: int):
    """List all articles."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.admin_list_articles(page, page_size, keyword)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Articles"), data, json_mode=True))
        else:
            click.echo(format_pagination_human(data, format_article_human, "All Articles"))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@admin_group.command("comments")
@click.option("--keyword", help="Search keyword")
@click.option("--page", default=1, help="Page number")
@click.option("--size", "page_size", default=10, help="Page size")
@click.pass_context
def admin_comments(ctx: click.Context, keyword: str, page: int, page_size: int):
    """List all comments."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.admin_list_comments(page, page_size, keyword)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Comments"), data, json_mode=True))
        else:
            click.echo(format_pagination_human(data, format_comment_human, "All Comments"))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@admin_group.command("audit")
@click.option("--actor", "actor_id", type=int, help="Filter by actor ID")
@click.option("--event", "event_type", help="Filter by event type")
@click.option("--start", "start_time", help="Start time (ISO format)")
@click.option("--end", "end_time", help="End time (ISO format)")
@click.option("--page", default=1, help="Page number")
@click.option("--size", "page_size", default=10, help="Page size")
@click.pass_context
def admin_audit(ctx: click.Context, actor_id: int, event_type: str, start_time: str, end_time: str, page: int, page_size: int):
    """List audit logs."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.admin_list_audit_logs(page, page_size, actor_id, event_type, start_time, end_time)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Audit logs"), data, json_mode=True))
        else:
            def format_audit(log):
                return f"[{log.get('created_at')}] {log.get('event_type')} by user#{log.get('actor_id')} - {log.get('result')}"
            click.echo(format_pagination_human(data, format_audit, "Audit Logs"))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@admin_group.group("review")
@click.pass_context
def admin_review_group(ctx: click.Context):
    """Admin review commands."""
    pass


@admin_review_group.command("pending")
@click.option("--page", default=1, help="Page number")
@click.option("--size", "page_size", default=10, help="Page size")
@click.pass_context
def admin_review_pending(ctx: click.Context, page: int, page_size: int):
    """List pending comments for review."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.admin_list_pending_comments(page, page_size)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Pending comments"), data, json_mode=True))
        else:
            def format_pending(c):
                return f"Comment #{c.get('id')}: \"{c.get('content')[:50]}...\" (Article: {c.get('article_title')})"
            click.echo(format_pagination_human(data, format_pending, "Pending Comments"))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@admin_review_group.command("approve")
@click.argument("comment_id", type=int)
@click.pass_context
def admin_review_approve(ctx: click.Context, comment_id: int):
    """Approve a comment."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.admin_review_comment(comment_id, True)
    if success:
        data = body.get("data", {})
        click.echo(format_success("Comment approved", data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@admin_review_group.command("reject")
@click.argument("comment_id", type=int)
@click.pass_context
def admin_review_reject(ctx: click.Context, comment_id: int):
    """Reject a comment."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.admin_review_comment(comment_id, False)
    if success:
        data = body.get("data", {})
        click.echo(format_success("Comment rejected", data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@admin_group.group("word")
@click.pass_context
def admin_word_group(ctx: click.Context):
    """Admin sensitive word management."""
    pass


@admin_word_group.command("list")
@click.option("--page", default=1, help="Page number")
@click.option("--size", "page_size", default=50, help="Page size")
@click.pass_context
def admin_word_list(ctx: click.Context, page: int, page_size: int):
    """List sensitive words."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.admin_list_sensitive_words(page, page_size)
    if success:
        data = body.get("data", {})
        if json_mode:
            click.echo(format_success(body.get("message", "Sensitive words"), data, json_mode=True))
        else:
            for word in data.get("list", []):
                click.echo(f"#{word.get('id')}: \"{word.get('word')}\" ({word.get('category')})")
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@admin_word_group.command("add")
@click.argument("word")
@click.option("--category", default="spam", help="Word category")
@click.pass_context
def admin_word_add(ctx: click.Context, word: str, category: str):
    """Add a sensitive word."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.admin_add_sensitive_word(word, category)
    if success:
        data = body.get("data", {})
        click.echo(format_success("Sensitive word added", data, json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


@admin_word_group.command("delete")
@click.argument("word_id", type=int)
@click.pass_context
def admin_word_delete(ctx: click.Context, word_id: int):
    """Delete a sensitive word."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    success, body = client.admin_delete_sensitive_word(word_id)
    if success:
        click.echo(format_success("Sensitive word deleted", json_mode=json_mode))
    else:
        click.echo(format_error(body.get("message", "Failed"), json_mode=json_mode))


# ============ Session Commands ============

@cli.group("session")
@click.pass_context
def session_group(ctx: click.Context):
    """Session management."""
    pass


@session_group.command("status")
@click.pass_context
def session_status(ctx: click.Context):
    """Show session status."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    state = client.get_session_state()
    if json_mode:
        click.echo(format_success("Session status", state.to_dict(), json_mode=True))
    else:
        if state.is_authenticated:
            role_str = "admin" if state.is_admin else "user"
            click.echo(f"Logged in as {state.username} (role: {role_str})")
        else:
            click.echo("Not logged in")


@session_group.command("clear")
@click.pass_context
def session_clear(ctx: click.Context):
    """Clear session."""
    client = ctx.obj["client"]
    json_mode = ctx.obj.get("json_mode", False)

    clear_session()
    click.echo(format_success("Session cleared", json_mode=json_mode))


# ============ REPL Mode ============

@cli.command("repl")
@click.pass_context
def repl(ctx: click.Context):
    """Start interactive REPL mode."""
    history_file = Path.home() / ".cli-anything-blog" / "history"
    history_file.parent.mkdir(parents=True, exist_ok=True)

    # Try to use prompt_toolkit for better REPL experience
    try:
        from prompt_toolkit import PromptSession
        from prompt_toolkit.history import FileHistory
        session = PromptSession(history=FileHistory(str(history_file)))
        prompt_func = lambda: session.prompt("blog> ").strip()
    except ImportError:
        # Fall back to basic input
        prompt_func = lambda: input("blog> ").strip()

    click.echo("CLI Anything - Blog System REPL")
    click.echo("Type 'help' for commands, 'exit' to quit\n")

    while True:
        try:
            text = prompt_func()
            if not text:
                continue
            if text.lower() in ("exit", "quit", "q"):
                click.echo("Goodbye!")
                break
            if text.lower() == "help":
                click.echo(ctx.get_help())
                continue

            # Parse and execute command
            try:
                # Create new context for each command
                new_ctx = cli.make_context(
                    cli.name,
                    text.split(),
                    parent=ctx.parent,
                )
                new_ctx.obj = ctx.obj
                cli.invoke(new_ctx)
            except click.ClickException as e:
                click.echo(f"Error: {e.message}")
            except SystemExit:
                pass  # Click raises SystemExit on some errors

        except KeyboardInterrupt:
            continue
        except EOFError:
            click.echo("Goodbye!")
            break


def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()