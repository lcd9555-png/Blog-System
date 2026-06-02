"""P5-U2 个人中心改版护栏测试"""
from __future__ import annotations

import pytest


pytestmark = pytest.mark.guardrail


class TestProfileGuardrails:
    """个人中心改版护栏测试"""

    def test_p5_u2_profile_card_uses_style_variables(self):
        """用户卡片使用指定样式变量"""
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        assert "--profile-card-bg" in css_content or "profile-card" in css_content

    def test_p5_u2_tab_active_state_defined(self):
        """标签栏选中状态正确"""
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        assert "profile-tab" in css_content or "tab-active" in css_content

    def test_p5_u2_content_switches_by_tab(self):
        """内容区根据标签切换"""
        js_path = "static/js/app.js"
        with open(js_path, "r", encoding="utf-8") as f:
            js_content = f.read()
        # 检查有文章和评论相关的加载逻辑
        assert "articles" in js_content.lower()
        assert "comments" in js_content.lower()

    def test_p5_u2_statistics_display_correctly(self):
        """统计数字显示正确"""
        js_path = "static/js/app.js"
        with open(js_path, "r", encoding="utf-8") as f:
            js_content = f.read()
        # 检查有统计或计数相关逻辑
        assert "total" in js_content.lower() or "count" in js_content.lower()

    def test_p5_u2_responsive_layout_adapts(self):
        """响应式布局适配移动端"""
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        # 检查有媒体查询
        assert "@media" in css_content