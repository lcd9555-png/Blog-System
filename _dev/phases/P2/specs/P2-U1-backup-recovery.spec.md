---
unit: P2-U1
phase: P2
status: spec
spec_author: Codex
created_at: 2026-04-03T00:00:00Z
---

# P2-U1 备份恢复可执行化 SPEC

## ① 元数据

- unit: `P2-U1`
- 目标：将备份恢复资产做成可执行 CLI + Shell wrapper，并补齐恢复演练模板

## ② 接口签名

```python
def build_backup_plan(backup_root: Path, db_name: str, timestamp: datetime, weekly_day: int) -> dict: ...
def execute_backup(plan: dict, source_file: Path | None, dry_run: bool) -> dict: ...
def build_restore_plan(backup_file: Path, output_dump: Path | None, dry_run: bool) -> dict: ...
def execute_restore(plan: dict, dry_run: bool) -> dict: ...
```

## ③ 禁止清单

- 禁止仅保留 shell 文本占位而无可测试执行引擎
- 禁止恢复流程跳过 SHA256 校验
- 禁止备份文件名偏离 `blog_backup_YYYYMMDD_HHMMSS.sql.gz`
- 禁止恢复演练文档只保留“待补充”而无字段说明和样例

## ④ 反例代码

```python
def unsafe_restore(backup_file):
    # 错误示例：未校验校验和，直接解压导入
    return f"gunzip -c {backup_file} | mysql blog"
```

## ⑤ 盘点表登记

- FC-P2-01 备份文件命名、daily/weekly 目录与清理策略
- FC-P2-02 SHA256 校验文件生成与恢复前校验
- FC-P2-03 恢复演练记录模板和执行说明

## ⑥ change_intents

change_intents:
  - add_ops_script

## Cross-file Impact 草表

| 文件 / 模式 | 原始意图 | 来源层 | 是否必须修改 | 备注 |
|------------|---------|--------|------------|------|
| `scripts/backup.sh` | add_ops_script | 层二锚点 | 是 | Linux wrapper |
| `scripts/restore.sh` | add_ops_script | 层二锚点 | 是 | Linux wrapper |
| `scripts/backup_runtime.py` | add_ops_script | 层二锚点 | 是 | 可测试备份执行引擎 |
| `scripts/restore_runtime.py` | add_ops_script | 层二锚点 | 是 | 可测试恢复执行引擎 |
| `docs/recovery_drill_log.md` | add_ops_script | 层二锚点 | 是 | 恢复演练模板 |
| `tests/guardrails/test_p2_u1_backup_guardrails.py` | add_ops_script | 层二锚点 | 是 | 备份恢复护栏 |
| `tests/activate/test_p2_u1_backup_activation.py` | add_ops_script | 层二锚点 | 是 | CLI 激活证明 |
