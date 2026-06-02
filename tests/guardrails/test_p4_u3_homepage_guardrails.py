"""P4-U3 首页改版护栏测试"""
from __future__ import annotations

import pytest


pytestmark = pytest.mark.guardrail


class TestHomepageGuardrails:
    """首页改版护栏测试"""

    def test_p4_u3_category_nav_uses_fixed_width_css_variable(self):
        """分类导航使用固定宽度 CSS 变量"""
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        assert "--category-nav-width" in css_content

    def test_p4_u3_article_title_uses_color_css_variable(self):
        """文章标题使用指定颜色 CSS 变量"""
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        assert "--article-title-color" in css_content

    def test_p4_u3_article_summary_max_two_lines(self):
        """文章摘要最多显示 2 行"""
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        # 检查 line-clamp 或 max-lines 相关样式
        assert "line-clamp" in css_content or "--summary-max-lines" in css_content or "max-lines" in css_content

    def test_p4_u3_interaction_data_displays_like_favorite_comment(self):
        """互动数据显示点赞、收藏、评论数"""
        js_path = "static/js/app.js"
        with open(js_path, "r", encoding="utf-8") as f:
            js_content = f.read()
        # 检查文章卡片渲染包含互动数据
        assert "like" in js_content.lower()
        assert "favorite" in js_content.lower() or "收藏" in js_content

    def test_p4_u3_responsive_breakpoint_defined(self):
        """响应式布局断点正确"""
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        # 检查响应式断点媒体查询 (Bootstrap 使用 991.98px 和 767.98px)
        assert "@media" in css_content
        assert "991.98px" in css_content or "992px" in css_content or "768px" in css_content or "767.98px" in css_content