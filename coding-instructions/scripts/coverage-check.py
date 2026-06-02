#!/usr/bin/env python3
"""
coverage-check.py — 功能覆盖盘点表健康检查 + 自动同步

读取 _dev/功能覆盖盘点表.md 中的 Markdown 表格，检测：
  - 无原子单元分配的行
  - 无 P 阶段分配的行
  - 当前阶段的未完成行
  - 全局统计（按阶段/按完成状态）

--sync 模式：
  从 DEV-STATE.yaml 读取各单元真实状态（frozen/complete → ✅，其余 → 🔄/⬜），
  回写盘点表的"状态"列，使表与脚本状态机保持一致。
  同时更新表头行下方的"功能覆盖统计"计数块。

用法:
  python coding-instructions/scripts/coverage-check.py                    # 默认检查
  python coding-instructions/scripts/coverage-check.py --phase P0         # 聚焦某阶段
  python coding-instructions/scripts/coverage-check.py --strict           # 有未分配行则失败
  python coding-instructions/scripts/coverage-check.py --sync             # 从 DEV-STATE 回写状态列
  python coding-instructions/scripts/coverage-check.py --sync --dry-run   # 仅预览，不写回

退出码: 0=健康/同步完成, 1=发现问题
"""

import argparse
import pathlib
import re
import sys
from collections import Counter, defaultdict
from typing import Optional

import yaml
from _stdio import configure_stdio

_ROOT          = pathlib.Path(__file__).resolve().parent.parent.parent
_DEV_STATE     = _ROOT / "_dev" / "DEV-STATE.yaml"
_COVERAGE_FILE = _ROOT / "_dev" / "功能覆盖盘点表.md"

# DEV-STATE unit_status → 盘点表状态列映射
_FROZEN_STATUSES = {"complete", "frozen"}
_ACTIVE_STATUSES = {"spec", "path", "test", "impl", "wired", "ui-spec"}


def load_yaml(path: pathlib.Path) -> Optional[dict]:
    if not path.exists():
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def parse_coverage_table(md_text: str) -> list[dict]:
    """解析 Markdown 表格为行字典列表，兼容多种列名"""
    rows = []
    header_re  = re.compile(r"^\|(.+)\|$")
    divider_re = re.compile(r"^\|[\s\-:|]+\|$")

    lines   = md_text.splitlines()
    headers = []

    for line in lines:
        line = line.strip()
        if not header_re.match(line):
            continue
        if divider_re.match(line):
            continue

        cells = [c.strip() for c in line.strip("|").split("|")]

        if not headers:
            # 第一个非分隔行为表头
            headers = [h.strip() for h in cells]
            continue

        if len(cells) != len(headers):
            continue

        row = dict(zip(headers, cells))
        rows.append(row)

    return rows, headers


def normalize_columns(rows: list[dict]) -> list[dict]:
    """规范化列名，兼容中英文变体"""
    COL_MAP = {
        # 原子单元
        "原子单元": "unit",
        "对应原子单元": "unit",
        "atomic_unit": "unit",
        # P 阶段 / 里程碑
        "P阶段": "phase",
        "阶段": "phase",
        "归属 Phase": "phase",
        "里程碑": "phase",
        "milestone": "phase",
        # 完成状态
        "完成状态": "status",
        "状态": "status",
        "state": "status",
        # 功能 ID
        "功能ID": "feat_id",
        "feat_id": "feat_id",
        "id": "feat_id",
        # 模块
        "功能模块": "module",
        "模块": "module",
        "module": "module",
        # 功能描述
        "功能点": "description",
        "功能描述": "description",
        "描述": "description",
        "description": "description",
        # 验收标准
        "验收标准": "criteria",
        "acceptance": "criteria",
    }
    normalized = []
    for row in rows:
        new_row = {}
        for k, v in row.items():
            norm_k = COL_MAP.get(k, k)
            new_row[norm_k] = v
        normalized.append(new_row)
    return normalized


def current_phase(dev_state: Optional[dict]) -> Optional[str]:
    if not dev_state:
        return None
    cs = dev_state.get("current_state", {})
    return cs.get("phase")


def build_unit_status_map(dev_state: dict) -> dict[str, str]:
    """
    从 DEV-STATE.yaml 的 phases.<Px>.units.<Px-Uy>.status 构建
    unit_id → 盘点表状态符号 的映射：
      frozen / complete → ✅
      spec/path/test/impl/wired/ui-spec → 🔄
      not-started / 其他 → ⬜
    """
    mapping: dict[str, str] = {}
    phases = dev_state.get("phases", {})
    for _phase_name, phase_data in phases.items():
        if not isinstance(phase_data, dict):
            continue
        for unit_id, unit_data in phase_data.get("units", {}).items():
            if not isinstance(unit_data, dict):
                continue
            raw_status = unit_data.get("status", "not-started")
            frozen_flag = unit_data.get("frozen", False)
            if frozen_flag or raw_status in _FROZEN_STATUSES:
                mapping[unit_id] = "✅"
            elif raw_status in _ACTIVE_STATUSES:
                mapping[unit_id] = "🔄"
            else:
                mapping[unit_id] = "⬜"
    return mapping


def sync_coverage_table(
    md_text: str,
    unit_status_map: dict[str, str],
    dry_run: bool,
) -> tuple[str, int]:
    """
    将盘点表 MD 文本中的状态列按 unit_status_map 回写。
    返回 (更新后的 md_text, 修改行数)。
    只修改"功能覆盖盘点表"主表中的行（含 Px-Uy 格式单元 ID 的数据行）。
    同时更新"功能覆盖统计"块的冻结数和覆盖率。
    """
    unit_id_re = re.compile(r"P\d+-U\d+")
    lines = md_text.splitlines(keepends=True)
    updated_lines: list[str] = []
    changes = 0

    # ── 第一遍：更新主表数据行的状态列 ────────────────────────────────────────
    in_main_table = False
    header_cols: list[str] = []

    for line in lines:
        stripped = line.rstrip("\n").strip()

        # 检测表头行（含"状态"列且含列分隔符）
        if "|" in stripped and ("状态" in stripped or "status" in stripped.lower()):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if len(cells) >= 4:
                in_main_table = True
                header_cols = cells
                updated_lines.append(line)
                continue

        # 分隔线行
        if in_main_table and re.match(r"^\|[\s\-:|]+\|$", stripped):
            updated_lines.append(line)
            continue

        # 数据行：必须在表内且含 Px-Uy 格式
        if in_main_table and "|" in stripped:
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if len(cells) != len(header_cols):
                in_main_table = False
                updated_lines.append(line)
                continue

            row = dict(zip(header_cols, cells))
            # 找到单元 ID 列
            unit_id = ""
            for col_name in ("对应原子单元", "原子单元", "unit"):
                if col_name in row:
                    m = unit_id_re.search(row[col_name])
                    if m:
                        unit_id = m.group()
                        break

            if unit_id and unit_id in unit_status_map:
                new_status = unit_status_map[unit_id]
                status_col = next(
                    (k for k in row if k in ("状态", "完成状态", "status")), None
                )
                if status_col and row.get(status_col) != new_status:
                    old_status = row[status_col]
                    row[status_col] = new_status
                    # 重新拼装行（保持列宽）
                    new_cells = [row[h] for h in header_cols]
                    new_line = "| " + " | ".join(new_cells) + " |\n"
                    updated_lines.append(new_line)
                    changes += 1
                    if dry_run:
                        print(f"    ~ {unit_id}: {old_status!r} → {new_status!r}")
                    continue

            updated_lines.append(line)
            continue

        # 离开表（空行或非表行）
        if in_main_table and not stripped.startswith("|"):
            in_main_table = False

        updated_lines.append(line)

    # ── 第二遍：更新"功能覆盖统计"块 ──────────────────────────────────────────
    new_md = "".join(updated_lines)
    new_md = _refresh_stats_block(new_md, unit_status_map)

    return new_md, changes


def _refresh_stats_block(md_text: str, unit_status_map: dict[str, str]) -> str:
    """重新计算各 Phase 的冻结数和覆盖率，更新统计表。"""
    # 从 unit_status_map 统计
    phase_total: dict[str, int] = {}
    phase_frozen: dict[str, int] = {}
    for uid, status in unit_status_map.items():
        m = re.match(r"(P\d+)-U\d+", uid)
        if not m:
            continue
        ph = m.group(1)
        phase_total[ph] = phase_total.get(ph, 0) + 1
        if status == "✅":
            phase_frozen[ph] = phase_frozen.get(ph, 0) + 1

    # 替换统计行（格式：| P0 | 4 | 4 | 2 | 50% |）
    stat_row_re = re.compile(
        r"(\|\s*)(P\d+)(\s*\|\s*)(\d+)(\s*\|\s*)(\d+)(\s*\|\s*)(\d+)(\s*\|\s*)[\d.]+%(\s*\|)"
    )

    def replace_stat(m: re.Match) -> str:
        ph = m.group(2).strip()
        total = phase_total.get(ph, int(m.group(4)))
        frozen = phase_frozen.get(ph, 0)
        pct = f"{frozen/total*100:.0f}%" if total else "0%"
        return f"| {ph} | {total} | {total} | {frozen} | {pct} |"

    new_md = stat_row_re.sub(replace_stat, md_text)

    # 更新总计行
    total_all = sum(phase_total.values())
    frozen_all = sum(phase_frozen.values())
    pct_all = f"{frozen_all/total_all*100:.2f}%" if total_all else "0%"
    total_row_re = re.compile(
        r"(\|\s*\*\*总计\*\*\s*\|\s*)\*\*\d+\*\*(\s*\|\s*)\*\*\d+\*\*(\s*\|\s*)\*\*\d+\*\*(\s*\|\s*)\*\*[\d.]+%\*\*(\s*\|)"
    )
    new_md = total_row_re.sub(
        f"| **总计** | **{total_all}** | **{total_all}** | **{frozen_all}** | **{pct_all}** |",
        new_md,
    )
    return new_md


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="功能覆盖盘点表健康检查 + 自动同步")
    parser.add_argument("--phase",   default=None,
                        help="聚焦某阶段（如 P0），显示该阶段未完成项")
    parser.add_argument("--strict",  action="store_true",
                        help="有未分配行则以退出码 1 失败")
    parser.add_argument("--sync",    action="store_true",
                        help="从 DEV-STATE.yaml 回写状态列到盘点表")
    parser.add_argument("--dry-run", action="store_true",
                        help="与 --sync 联用：只预览变更，不写回文件")
    args = parser.parse_args()

    print(f"\n{'='*62}")
    print(f"  COVERAGE CHECK  —  功能覆盖盘点表健康检查")
    print(f"{'='*62}")

    if not _COVERAGE_FILE.exists():
        print(f"\n  ❌ 盘点表文件不存在: {_COVERAGE_FILE.relative_to(_ROOT).as_posix()}")
        sys.exit(1)

    dev_state   = load_yaml(_DEV_STATE)
    focus_phase = args.phase or current_phase(dev_state)
    print(f"  文件: {_COVERAGE_FILE.relative_to(_ROOT).as_posix()}")
    if focus_phase:
        print(f"  焦点阶段: {focus_phase}")

    md_text           = _COVERAGE_FILE.read_text(encoding="utf-8")
    raw_rows, headers = parse_coverage_table(md_text)

    if not raw_rows:
        print(f"\n  ⚠️  未解析到任何表格行（请检查表格格式）")
        sys.exit(0)

    rows = normalize_columns(raw_rows)

    # ── --sync 模式：先回写再检查 ──────────────────────────────────────────────
    sync_changes = 0
    if args.sync:
        if not dev_state:
            print(f"\n  ❌ DEV-STATE.yaml 不存在，无法同步")
            sys.exit(1)
        unit_status_map = build_unit_status_map(dev_state)
        print(f"\n  🔄 同步模式{'（DRY-RUN）' if args.dry_run else ''}")
        new_md, sync_changes = sync_coverage_table(md_text, unit_status_map, args.dry_run)
        if sync_changes == 0:
            print(f"  ✅ 无需更新（已与 DEV-STATE 一致）")
        else:
            print(f"  ✅ 变更行数: {sync_changes}")
            if not args.dry_run:
                _COVERAGE_FILE.write_text(new_md, encoding="utf-8")
                print(f"  已写回: {_COVERAGE_FILE.relative_to(_ROOT).as_posix()}")
                # 重新解析更新后的文本
                md_text = new_md
                raw_rows, headers = parse_coverage_table(md_text)
                rows = normalize_columns(raw_rows)

    issues = check_rows(rows, focus_phase, args.strict)

    if issues == 0:
        print(f"\n  ✅ 盘点表健康  ({len(rows)} 行, 0 问题)")
    else:
        print(f"\n  ❌ 盘点表发现 {issues} 个问题")

    print(f"{'='*62}\n")
    sys.exit(1 if issues > 0 else 0)


def check_rows(
    rows: list[dict],
    focus_phase: Optional[str],
    strict: bool,
) -> int:
    """检查所有行，返回发现的问题数量"""
    issues = 0

    # Helper: 空检测
    def empty(v: str) -> bool:
        return not v or v.strip() in ("", "-", "—", "N/A", "待分配", "TBD")

    unassigned_unit  = [r for r in rows if empty(r.get("unit", ""))]
    unassigned_phase = [r for r in rows if empty(r.get("phase", ""))]
    incomplete_phase = []
    if focus_phase:
        incomplete_phase = [
            r for r in rows
            if (r.get("phase", "") or "").strip() == focus_phase
            and not empty(r.get("status", "")) is False  # 非空但未完成
            and r.get("status", "").strip() not in ("✅", "完成", "done", "DONE", "√")
        ]

    # ─── 统计 ──────────────────────────────────────────────────────────────
    by_phase  = Counter()
    by_status = Counter()
    for r in rows:
        by_phase[r.get("phase", "未分配").strip() or "未分配"] += 1
        by_status[r.get("status", "未标注").strip() or "未标注"] += 1

    print(f"\n  📊 按阶段统计 ({len(rows)} 行)")
    for ph, cnt in sorted(by_phase.items()):
        marker = " ◀ 当前" if ph == focus_phase else ""
        print(f"     {ph:12s} : {cnt} 行{marker}")

    print(f"\n  📊 按完成状态统计")
    for st, cnt in sorted(by_status.items()):
        print(f"     {st:12s} : {cnt} 行")

    # ─── 问题报告 ──────────────────────────────────────────────────────────
    if unassigned_unit:
        lvl = "❌" if strict else "⚠️ "
        print(f"\n  {lvl} {len(unassigned_unit)} 行未分配原子单元:")
        for r in unassigned_unit[:5]:
            fid  = r.get("feat_id", "?")
            desc = r.get("description", r.get("module", "?"))[:40]
            print(f"       [{fid}] {desc}")
        if len(unassigned_unit) > 5:
            print(f"       ... and {len(unassigned_unit)-5} more")
        if strict:
            issues += len(unassigned_unit)

    if unassigned_phase:
        lvl = "❌" if strict else "⚠️ "
        print(f"\n  {lvl} {len(unassigned_phase)} 行未分配 P 阶段:")
        for r in unassigned_phase[:5]:
            fid  = r.get("feat_id", "?")
            desc = r.get("description", r.get("module", "?"))[:40]
            print(f"       [{fid}] {desc}")
        if len(unassigned_phase) > 5:
            print(f"       ... and {len(unassigned_phase)-5} more")
        if strict:
            issues += len(unassigned_phase)

    if focus_phase and incomplete_phase:
        print(f"\n  ⚠️  阶段 {focus_phase} 有 {len(incomplete_phase)} 行未完成:")
        for r in incomplete_phase[:10]:
            fid    = r.get("feat_id", "?")
            unit   = r.get("unit", "-")
            status = r.get("status", "-")
            desc   = r.get("description", r.get("module", "?"))[:40]
            print(f"       [{fid}] {unit:12s} [{status}] {desc}")
        if len(incomplete_phase) > 10:
            print(f"       ... and {len(incomplete_phase)-10} more")

    return issues


if __name__ == "__main__":
    main()

