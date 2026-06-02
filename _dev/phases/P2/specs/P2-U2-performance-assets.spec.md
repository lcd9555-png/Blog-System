---
unit: P2-U2
phase: P2
status: spec
spec_author: Codex
created_at: 2026-04-03T00:00:00Z
---

# P2-U2 性能采集与压测资产 SPEC

## ① 元数据
- unit: `P2-U2`
- 目标：补齐 TRD 7 要求的压测执行脚本、请求耗时采集、日志汇总脚本、前端页面耗时采样片段，并提供 Windows 本地部署与本地压测启动资产

## ② 接口签名

```python
def run_load_test(
    base_url: str,
    scenario_name: str,
    concurrency: int,
    duration_seconds: int,
    think_time_min: float,
    think_time_max: float,
    timeout_seconds: float,
    output_path: Path | None = None,
) -> dict: ...

def summarize_request_log(log_file: Path, output_path: Path | None = None) -> dict: ...

def collect_browser_metrics() -> dict: ...
```

## ③ 禁止清单

- 禁止压测脚本绕过真实 HTTP 入口，直接导入 Flask service 冒充压测
- 禁止性能报告填写伪造的 P95、5xx、页面加载时间结果
- 禁止请求耗时日志缺少 `trace_id`、`path`、`method`、`status`、`duration_ms`、`timestamp`
- 禁止 Windows 本地部署仍依赖 `bash`/`sh` 入口才能启动

## ④ 反例代码

```python
def fake_load_test(app):
    # 错误示例：没有真实 HTTP 请求，也没有并发与耗时统计
    with app.test_request_context("/api/v1/article/list"):
        return {"p95_ms": 12, "http_5xx_total": 0}
```

## ⑤ 盘点表登记
- FC-P2-04 压测报告与性能采集资产
- FC-P2-05 Windows 本地部署与启动资产

## ⑥ change_intents

change_intents:
  - add_performance_ops
  - add_event_flow

## Observability Contract
```yaml
observability:
  trigger: "执行本地压测、生成日志汇总或采集浏览器页面耗时样本时"
  audit_events: []
  metrics:
    - id: MET01
      name: request_duration_ms
      trigger: "HTTP 请求完成并写入应用日志"
      test_fn: test_p2_u2_http_load_test_generates_metrics_and_log_summary
    - id: MET02
      name: load_test_http_5xx_total
      trigger: "压测脚本执行完成并输出 JSON 摘要"
      test_fn: test_p2_u2_http_load_test_generates_metrics_and_log_summary
    - id: MET03
      name: dom_content_loaded_ms
      trigger: "浏览器性能采样片段执行完成"
      test_fn: test_p2_u2_perf_assets_publish_required_metric_names
  log_rules:
    - id: LOG01
      scenario: "后端请求耗时日志"
      level: INFO
      required_fields: [trace_id, path, method, status, duration_ms, timestamp]
      test_fn: test_p2_u2_http_load_test_generates_metrics_and_log_summary
```

## ⑦ Cross-file Impact 草表

| 文件 / 模式 | 原子意图 | 来源层 | 是否必须修改 | 备注 |
|------------|---------|--------|------------|------|
| `app/middleware/request_context.py` | add_event_flow | 层二锚点 | 是 | 记录请求耗时与 trace_id |
| `scripts/load_test_runtime.py` | add_performance_ops | 层二锚点 | 是 | 本地压测执行入口 |
| `scripts/perf_report_runtime.py` | add_performance_ops | 层二锚点 | 是 | 解析应用日志并汇总 P95 |
| `scripts/browser_perf_snippet.js` | add_performance_ops | 层二锚点 | 是 | 页面加载耗时采样片段 |
| `scripts/windows_dev_setup.ps1` | add_performance_ops | 层二锚点 | 是 | Windows 本地环境初始化 |
| `scripts/windows_dev_start.ps1` | add_performance_ops | 层二锚点 | 是 | Windows 本地启动入口 |
| `scripts/windows_dev_test.ps1` | add_performance_ops | 层二锚点 | 是 | Windows 本地测试入口 |
| `docs/performance_test_report.md` | add_performance_ops | 层二锚点 | 是 | 压测与采样报告模板 |
| `docs/windows_local_deployment.md` | add_performance_ops | 层二锚点 | 是 | 本地部署说明 |
| `tests/guardrails/test_p2_u2_performance_guardrails.py` | add_performance_ops | 层二锚点 | 是 | 性能与部署资产护栏 |
| `tests/activate/test_p2_u2_performance_activation.py` | add_performance_ops | 层二锚点 | 是 | CLI -> HTTP -> 日志汇总激活证明 |
| `_dev/INTENT-TOPOLOGY.yaml` | add_performance_ops | 层二锚点 | 是 | 补齐 P2-U2 锚点映射 |
| `_dev/功能覆盖盘点表.md` | add_performance_ops | 层二锚点 | 是 | 同步 P2-U2 状态 |
