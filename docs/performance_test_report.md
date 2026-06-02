# Performance Test Report

## Scope

- TRD 7.1: 100 并发用户，持续 5 分钟
- TRD 7.2: 后端记录 `request_duration_ms`，前端采集 `dom_content_loaded_ms`
- TRD 7.3: 关注 `P95`、`load_test_http_5xx_total`、页面加载时间与慢查询

## Local Commands

```powershell
powershell -ExecutionPolicy Bypass -File scripts/windows_dev_setup.ps1 -PythonExe "<python.exe>"
powershell -ExecutionPolicy Bypass -File scripts/windows_dev_start.ps1
```

```powershell
& .\.venv\Scripts\python.exe scripts\load_test_runtime.py --base-url http://127.0.0.1:5000 --scenario smoke --requests 20
& .\.venv\Scripts\python.exe scripts\perf_report_runtime.py --log-file instance\logs\blog.log
```

## Browser Probe

在浏览器控制台执行 `scripts/browser_perf_snippet.js` 中的 `collect_browser_metrics()`，记录 `dom_content_loaded_ms` 和 `load_event_ms`。

## Records

| 日期 | 场景 | 并发数 | 请求数/时长 | P95 响应时间 | load_test_http_5xx_total | dom_content_loaded_ms | 结论 |
|------|------|--------|-------------|---------------|---------------------------|-----------------------|------|
| 待补充 | smoke / acceptance | 待补充 | 待补充 | 待补充 | 待补充 | 待补充 | 待补充 |
