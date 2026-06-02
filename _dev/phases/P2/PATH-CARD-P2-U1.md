# PATH-CARD-P2-U1

## Entry
- `python scripts/backup_runtime.py --dry-run`
- `python scripts/restore_runtime.py --dry-run --backup-file <file>`

## Execution Path
- CLI -> runtime parser -> backup/restore plan builder -> checksum/retention logic -> JSON summary

## Wiring Points
- `scripts/backup.sh`: 部署入口，转发到 Python runtime
- `scripts/restore.sh`: 部署入口，转发到 Python runtime
- `docs/recovery_drill_log.md`: 恢复演练模板与记录格式

## 必须修改的既有文件
- `scripts/backup.sh`
- `scripts/restore.sh`
- `docs/recovery_drill_log.md`

## Activation Proof
- `test_p2_u1_backup_runtime_dry_run_outputs_daily_and_weekly_plan`
- `test_p2_u1_restore_runtime_validates_checksum_and_emits_restore_plan`

## change_intents
change_intents:
  - add_ops_script

## Activation Contract
```yaml
activation_entry_type: cli_command
minimum_activation_level: L2
forbidden_test_shortcuts:
  - direct_import_as_first_call
  - repository_direct_call_without_route
```

## Actual Touched Files
- _dev/INTENT-TOPOLOGY.yaml
- _dev/phases/P2/PATH-CARD-P2-U1.md
- _dev/phases/P2/specs/P2-U1-backup-recovery.spec.md
- _dev/功能覆盖盘点表.md
- docs/performance_test_report.md
- docs/recovery_drill_log.md
- scripts/backup.sh
- scripts/backup_runtime.py
- scripts/restore.sh
- scripts/restore_runtime.py
- tests/activate/test_p2_u1_backup_activation.py
- tests/guardrails/test_p2_u1_backup_guardrails.py
