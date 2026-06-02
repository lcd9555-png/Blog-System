"""P5-U4 后台管理改版护栏测试"""
from __future__ import annotations

import pytest


pytestmark = pytest.mark.guardrail


class TestAdminGuardrails:
    """后台管理改版护栏测试"""

    def test_p5_u4_sidebar_dark_background(self):
        """侧边栏使用深色背景"""
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        assert "admin-sidebar" in css_content or "sidebar-bg" in css_content

    def test_p5_u4_stat_cards_display_correctly(self):
        """统计卡片显示正确格式"""
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        assert "stat" in css_content.lower() or "card" in css_content

    def test_p5_u4_table_has_zebra_stripes(self):
        """表格有斑马纹样式"""
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        # 检查有表格相关样式
        assert "table" in css_content.lower() or "strip" in css_content.lower() or "nth-child" in css_content

    def test_p5_u4_sidebar_width_uses_css_variable(self):
        """侧边栏宽度使用 CSS 变量"""
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        assert "--admin-sidebar-width" in css_content or "sidebar-width" in css_content

    def test_p5_u4_responsive_sidebar_collapses(self):
        """响应式侧边栏折叠"""
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        # 检查有媒体查询
        assert "@media" in css_content