# PATH-CARD-P2-U2

## Entry
- `python scripts/load_test_runtime.py --base-url http://127.0.0.1:5000 --scenario smoke --duration-seconds 30`
- `python scripts/perf_report_runtime.py --log-file instance/logs/blog.log`
- `powershell -File scripts/windows_dev_start.ps1`

## Execution Path
- PowerShell / CLI -> runtime parser -> real HTTP requests -> Flask middleware -> app log file -> performance report summarizer -> Markdown / JSON output

## Wiring Points
- `app/middleware/request_context.py`: 为每个请求补充 `trace_id` 与 `duration_ms` 日志
- `scripts/load_test_runtime.py`: 压测入口，命中真实 HTTP 路径并输出指标摘要
- `scripts/perf_report_runtime.py`: 解析应用日志并汇总 P95 / 5xx / 路径级指标
- `scripts/windows_dev_setup.ps1`: Windows 本地环境初始化
- `scripts/windows_dev_start.ps1`: Windows 本地启动入口

## 必须修改的既有文件
- `app/middleware/request_context.py`
- `docs/performance_test_report.md`
- `_dev/INTENT-TOPOLOGY.yaml`
- `_dev/功能覆盖盘点表.md`

## Activation Proof
- `test_p2_u2_http_load_test_generates_metrics_and_log_summary`
- `test_p2_u2_windows_setup_script_supports_repo_local_venv`

## change_intents
change_intents:
  - add_performance_ops
  - add_event_flow

## Activation Contract
```yaml
activation_entry_type: cli_command
minimum_activation_level: L2
forbidden_test_shortcuts:
  - direct_import_as_first_call
  - repository_direct_call_without_route
```

## Actual Touched Files
- _dev/DEV-STATE-SCHEMA.yaml
- _dev/BUILD-MANIFEST.md
- _dev/INTENT-TOPOLOGY.yaml
- _dev/PLACEHOLDER-LEDGER.yaml
- _dev/phases/P2/PATH-CARD-P2-U2.md
- _dev/phases/P2/specs/P2-U2-performance-assets.spec.md
- _dev/功能覆盖盘点表.md
- app/middleware/request_context.py
- coding-instructions/scripts/_stdio.py
- coding-instructions/scripts/build-manifest-append.py
- coding-instructions/scripts/coverage-check.py
- coding-instructions/scripts/freeze-check.py
- coding-instructions/scripts/intent-query.py
- coding-instructions/scripts/obs-check.py
- coding-instructions/scripts/pre-freeze-sync.py
- coding-instructions/scripts/protocol-guard.py
- coding-instructions/scripts/scan-placeholders.py
- coding-instructions/scripts/session-end.py
- coding-instructions/scripts/session-start.py
- coding-instructions/scripts/spec-check.py
- coding-instructions/scripts/state-update.py
- coding-instructions/scripts/sync-intent-topology.py
- coding-instructions/scripts/sync-path-card.py
- coding-instructions/scripts/sync-placeholders.py
- docs/performance_test_report.md
- docs/windows_local_deployment.md
- scripts/browser_perf_snippet.js
- scripts/load_test_runtime.py
- scripts/perf_report_runtime.py
- scripts/windows_dev_setup.ps1
- scripts/windows_dev_start.ps1
- scripts/windows_dev_test.ps1
- tests/activate/test_p2_u2_performance_activation.py
- tests/guardrails/test_p2_u2_performance_guardrails.py
