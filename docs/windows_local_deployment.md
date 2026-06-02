# Windows Local Deployment

## Runtime

- Windows PowerShell
- Python 3.13+
- Repo-local virtual environment: `.venv`
- Default database: `instance/blog.db`

## Setup

```powershell
powershell -ExecutionPolicy Bypass -File scripts/windows_dev_setup.ps1 -PythonExe "C:\path\to\python.exe"
```

如果本机没有 `py` 或 `python` 命令，直接传绝对路径给 `-PythonExe`。

## Start

```powershell
powershell -ExecutionPolicy Bypass -File scripts/windows_dev_start.ps1
```

默认启动 `run.py`，首次启动会自动创建 SQLite 数据库、管理员账号和默认分类。

## Test

```powershell
powershell -ExecutionPolicy Bypass -File scripts/windows_dev_test.ps1
```

## Performance Assets

- `scripts/load_test_runtime.py`: 本地压测入口
- `scripts/perf_report_runtime.py`: 汇总 `instance/logs/blog.log`
- `scripts/browser_perf_snippet.js`: 浏览器页面耗时采样片段
- `docs/performance_test_report.md`: 压测记录模板
