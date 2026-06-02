"""
tests/guardrails/test_p4_u1_guardrails.py
==========================================
P4-U1 护栏测试：前端框架 + 任务管理

SPEC 来源：_dev/phases/P4/specs/P4-U1-前端框架+任务管理.spec.md

约束来源：
  #44  技术栈锁定（React 18 + TypeScript + Vite + Zustand + TanStack Query + Axios）
  #45  SSE 优先（EventSource），禁止以 WebSocket 替代 SSE 作为主同步机制

【TDD RED 阶段】：
  前端实现文件不存在时，这些测试以 pytest.fail() 提前中止（不抛裸 FileNotFoundError）。
  实现完成后所有测试应 GREEN（10/10）。

测试分 5 组：
  - TestFrontendApiTypedResponses      (2): API 层所有函数使用 Zod .parse()（共识 #44）
  - TestFrontendNoHardcodedUrls        (2): API client 无硬编码 URL，使用 import.meta.env（共识 #44）
  - TestFrontendNoDirectFetch          (2): View 层无裸 fetch() 调用（共识 #44）
  - TestFrontendSseExponentialBackoff  (2): useSSE hook 包含指数退避重连逻辑（共识 #45）
  - TestFrontendImmutableStoreUpdates  (2): Zustand Store 使用不可变更新模式
"""
from __future__ import annotations

import pathlib
import re

import pytest

from tests.guardrails._phase_compat import phase_ge, read_dev_state_field

_ROOT        = pathlib.Path(__file__).resolve().parent.parent.parent
_FRONTEND    = _ROOT / "frontend" / "src"

# ── 关键实现文件路径 ──────────────────────────────────────────────────────────
_CLIENT_TS          = _FRONTEND / "api" / "client.ts"
_TASKS_TS           = _FRONTEND / "api" / "tasks.ts"
_AGENTS_TS          = _FRONTEND / "api" / "agents.ts"
_USE_SSE_TS         = _FRONTEND / "hooks" / "useSSE.ts"
_TASK_DETAIL_STORE  = _FRONTEND / "stores" / "taskDetailStore.ts"
_TASK_LIST_VIEW     = _FRONTEND / "views" / "TaskListView.tsx"
_TASK_DETAIL_VIEW   = _FRONTEND / "views" / "TaskDetailView.tsx"

# ──────────────────────────────────────────────────────────────────────────────
# 辅助：文件存在检查（TDD RED → pytest.fail）
# ──────────────────────────────────────────────────────────────────────────────

def _require_file(path: pathlib.Path) -> str:
    """读取文件内容；文件不存在则以 pytest.fail() 中止（RED 状态）。"""
    if not path.exists():
        pytest.fail(
            f"{path.relative_to(_ROOT)} 不存在 —— "
            "P4-U1 实现文件尚未创建，这是预期的 RED 状态。"
        )
    return path.read_text(encoding="utf-8")


def _is_fg17_or_higher() -> bool:
    """FG17+ 阶段已收敛到 Socket.IO，useSSE 断言应禁用。"""
    phase = read_dev_state_field("current_phase")
    return phase_ge(phase, "FG17")


# ═══════════════════════════════════════════════════════════════════════════════
# Group 1: API 层必须使用 Zod .parse() 做类型化响应验证（共识 #44）
# ═══════════════════════════════════════════════════════════════════════════════

class TestFrontendApiTypedResponses:
    """
    核心护栏：API 函数必须通过 Zod schema 的 .parse() 或 .safeParse() 验证
    服务端响应，禁止裸 cast（as TaskRun[] 等）。

    对应 DEV-STATE 登记测试函数：test_frontend_api_calls_use_typed_responses
    """

    def test_frontend_api_calls_use_typed_responses(self) -> None:
        """核心门控：tasks.ts 中每次 axios 调用后必须跟随 .parse()。

        判断逻辑：
          - 文件中必须出现至少 3 处 .parse( 调用（getTasks / getTaskDetail / getTaskEvents）
          - 文件中不得出现 `as TaskRun` / `as AgentSpec` 等裸类型断言
            （res.data as XXX 表示绕过了 Zod 验证）

        若此测试失败：
          1) tasks.ts 不存在 → 创建文件（RED 正常）
          2) 文件存在但无 .parse() → 补充 Zod schema 验证
          3) 存在裸 cast → 删除 `as XXX`，改用 Schema.parse(res.data)
        """
        content = _require_file(_TASKS_TS)

        parse_calls = len(re.findall(r"\.parse\s*\(", content))
        assert parse_calls >= 3, (
            f"tasks.ts 中只找到 {parse_calls} 处 .parse() 调用，"
            "getTasks / getTaskDetail / getTaskEvents 每个函数各需一处 Zod 验证。"
        )

        # 禁止裸 cast：`as TaskRun` / `as AgentSpec[]` 等
        bare_casts = re.findall(r"\bres\.data\s+as\s+\w", content)
        assert not bare_casts, (
            f"tasks.ts 存在 {len(bare_casts)} 处裸 cast（res.data as ...），"
            "必须改为 Schema.parse(res.data)：" + str(bare_casts[:3])
        )

    def test_agents_api_uses_zod_parse(self) -> None:
        """agents.ts 的 getAgentSpecs 函数必须使用 Zod .parse()。"""
        content = _require_file(_AGENTS_TS)

        parse_calls = len(re.findall(r"\.parse\s*\(", content))
        assert parse_calls >= 1, (
            f"agents.ts 中未找到 .parse() 调用，"
            "getAgentSpecs 必须用 z.array(AgentSpecSchema).parse(res.data)。"
        )

        bare_casts = re.findall(r"\bres\.data\s+as\s+\w", content)
        assert not bare_casts, (
            f"agents.ts 存在 {len(bare_casts)} 处裸 cast，必须改为 Zod .parse()。"
        )


# ═══════════════════════════════════════════════════════════════════════════════
# Group 2: 禁止硬编码 API URL（共识 #44）
# ═══════════════════════════════════════════════════════════════════════════════

class TestFrontendNoHardcodedUrls:
    """API client 必须通过 import.meta.env.VITE_API_BASE_URL 获取 baseURL，
    禁止硬编码 http:// 或 https:// 字符串出现在 client.ts 中。"""

    def test_client_uses_vite_env_not_hardcoded_url(self) -> None:
        """client.ts 的 baseURL 必须来自 import.meta.env，不得硬编码 localhost 或 IP。

        若此测试失败：删除硬编码 URL，改为 import.meta.env.VITE_API_BASE_URL。
        """
        content = _require_file(_CLIENT_TS)

        # 必须出现 import.meta.env 或 VITE_API_BASE_URL
        assert "import.meta.env" in content or "VITE_API_BASE_URL" in content, (
            "client.ts 未找到 import.meta.env / VITE_API_BASE_URL，"
            "baseURL 必须通过 Vite 环境变量注入。"
        )

        # 禁止出现 http:// 或 https:// 裸字符串（.env.example 文件不在此检查范围）
        hardcoded = re.findall(r"""['"`]https?://[^'"`\s]+['"`]""", content)
        assert not hardcoded, (
            f"client.ts 发现 {len(hardcoded)} 处硬编码 URL：{hardcoded[:3]}，"
            "请删除并改用 import.meta.env.VITE_API_BASE_URL。"
        )

    def test_tasks_api_no_hardcoded_base_url(self) -> None:
        """tasks.ts 不应出现硬编码 http:// URL；API 路径使用相对路径（/api/v1/...）。"""
        content = _require_file(_TASKS_TS)

        hardcoded = re.findall(r"""['"`]https?://[^'"`\s]+['"`]""", content)
        assert not hardcoded, (
            f"tasks.ts 发现 {len(hardcoded)} 处硬编码 URL：{hardcoded[:3]}。"
            "API 路径应为相对路径（如 '/api/v1/tasks'），baseURL 在 client.ts 统一配置。"
        )


# ═══════════════════════════════════════════════════════════════════════════════
# Group 3: View 层禁止直接 fetch()（共识 #44）
# ═══════════════════════════════════════════════════════════════════════════════

class TestFrontendNoDirectFetch:
    """React View 组件内禁止使用裸 fetch() 调用，所有数据获取必须通过 TanStack Query hook。"""

    def test_task_list_view_no_bare_fetch(self) -> None:
        """TaskListView.tsx 不得出现裸 fetch( 调用（共识 #44）。

        若此测试失败：删除 useEffect + fetch 模式，改用 useTaskList hook。
        """
        content = _require_file(_TASK_LIST_VIEW)

        # 检测裸 fetch( —— 排除注释行
        non_comment_lines = [
            line for line in content.splitlines()
            if not line.strip().startswith("//")
        ]
        bare_fetch_lines = [
            line for line in non_comment_lines
            if re.search(r"\bfetch\s*\(", line)
        ]
        assert not bare_fetch_lines, (
            f"TaskListView.tsx 发现 {len(bare_fetch_lines)} 行裸 fetch() 调用：\n"
            + "\n".join(bare_fetch_lines[:3])
            + "\n请改用 useTaskList hook（TanStack Query）。"
        )

    def test_task_detail_view_no_bare_fetch(self) -> None:
        """TaskDetailView.tsx 不得出现裸 fetch( 调用（共识 #44）。"""
        content = _require_file(_TASK_DETAIL_VIEW)

        non_comment_lines = [
            line for line in content.splitlines()
            if not line.strip().startswith("//")
        ]
        bare_fetch_lines = [
            line for line in non_comment_lines
            if re.search(r"\bfetch\s*\(", line)
        ]
        assert not bare_fetch_lines, (
            f"TaskDetailView.tsx 发现 {len(bare_fetch_lines)} 行裸 fetch() 调用：\n"
            + "\n".join(bare_fetch_lines[:3])
        )


# ═══════════════════════════════════════════════════════════════════════════════
# Group 4: useSSE hook 包含指数退避重连逻辑（共识 #45）
# ═══════════════════════════════════════════════════════════════════════════════

class TestFrontendSseExponentialBackoff:
    """useSSE hook 必须实现 SSE 断线指数退避重连，禁止仅用单次 EventSource 而无重连。"""

    def test_sse_hook_file_exists_and_uses_eventsource(self) -> None:
        """useSSE.ts 必须存在，且使用 EventSource（共识 #45）。

        若此测试失败：
          1) 文件不存在 → 创建（RED 正常）
          2) 文件存在但无 EventSource → 使用 EventSource 而非 WebSocket
        """
        if _is_fg17_or_higher():
            assert not _USE_SSE_TS.exists(), (
                "FG17+ 门控未通过：检测到遗留 useSSE.ts，"
                "FG17-U1 后应仅保留 Socket.IO 单通道实时链路。"
            )
            return

        content = _require_file(_USE_SSE_TS)

        assert "EventSource" in content, (
            "useSSE.ts 未找到 EventSource，"
            "SSE 连接必须使用 new EventSource(url) —— 共识 #45 禁止以 WebSocket 替代。"
        )

    def test_sse_hook_has_exponential_backoff(self) -> None:
        """useSSE.ts 必须包含指数退避逻辑（乘法因子 * 2 或 Math.min 上限约束）。

        若此测试失败：在 onerror 回调中添加 retryDelay = Math.min(retryDelay * 2, MAX_MS) 逻辑。
        """
        if _is_fg17_or_higher():
            # FG17+ 已删除 useSSE，重连语义由 Socket.IO 客户端接管。
            return

        content = _require_file(_USE_SSE_TS)

        # 指数退避特征：乘以 2（* 2）+ Math.min（上限约束）或等效写法
        has_multiply = bool(re.search(r"\*\s*2\b", content))
        has_min_cap  = "Math.min" in content or "MAX_RETRY" in content or "30_000" in content or "30000" in content

        assert has_multiply and has_min_cap, (
            "useSSE.ts 指数退避逻辑不完整："
            f"找到乘以2={'是' if has_multiply else '否'}，"
            f"找到上限约束={'是' if has_min_cap else '否'}。"
            "要求：retryDelayRef.current = Math.min(retryDelayRef.current * 2, MAX_RETRY_DELAY_MS)"
        )


# ═══════════════════════════════════════════════════════════════════════════════
# Group 5: Zustand Store 使用不可变更新模式
# ═══════════════════════════════════════════════════════════════════════════════

class TestFrontendImmutableStoreUpdates:
    """taskDetailStore 的 updateNodeState 和 appendEvent 必须返回新对象，
    不得原地修改 Map 或数组。"""

    def test_store_update_node_state_creates_new_map(self) -> None:
        """taskDetailStore.ts 的 updateNodeState 实现必须创建新 Map（不可变更新）。

        若此测试失败：将 prev.graphState.set(...) 改为 new Map(prev.graphState).set(...)。
        """
        content = _require_file(_TASK_DETAIL_STORE)

        # 不可变 Map 创建的特征：new Map(
        assert "new Map(" in content, (
            "taskDetailStore.ts 的 updateNodeState 未找到 'new Map(' 模式，"
            "必须用 new Map(prev.graphState).set(nodeId, state) 实现不可变更新。"
        )

    def test_store_append_event_creates_new_array(self) -> None:
        """taskDetailStore.ts 的 appendEvent 实现必须返回新数组（spread 或 concat）。

        若此测试失败：将 prev.events.push(event) 改为 [...prev.events, event]。
        """
        content = _require_file(_TASK_DETAIL_STORE)

        # 新数组的典型模式：spread 运算符 + array literal
        has_spread_append = bool(re.search(r"\[\s*\.\.\.\w+\.events", content))
        has_concat        = bool(re.search(r"\.events\.concat\(", content))

        assert has_spread_append or has_concat, (
            "taskDetailStore.ts 的 appendEvent 未找到不可变数组更新模式（[...prev.events, event]），"
            "禁止使用 .push()（原地修改）。"
        )
