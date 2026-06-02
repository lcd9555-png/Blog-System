---
unit: U3
title: 会话管理
version: v2.4
stage: session
depends: [U0v24]
provides: [Resume协议, DEV-STATE模板, BUILD-MANIFEST模板, 健康快照, 快速路径]
context_budget: ~600 tokens
---

# U3 会话管理（新 Session 启动时加载）

> 前置：U0-核心原则

---

## Session Resume 协议（6 步，顺序不可颠倒，禁止跳步）

> **脚本入口**（推荐）：`python coding-instructions/scripts/session-start.py`  
> 自动完成 Step 0.5 / Step 1 / Step 3 / Step 5 的机械核查，输出 ~30 行摘要。  
> LLM 只需：①阅读输出 ②声明本次目标 ③等待人工确认。  
> 若脚本报告 ❌，停止并等待人工处理；若全部 ✅，直接跳到下方"Step 0：任务意图声明"。

### Step 0：任务意图声明（必须首先执行）
- LLM 用 1-2 句声明本次目标：`"本次 Session 目标：完成 P2-U3 IMPL"`
- 等待人工确认"意图正确"再继续
- ⚠️ 禁止跳过（防止 Resume 过程迷失）

### Step 0.5 + 1 + 3 + 5：脚本一次完成

```bash
python coding-instructions/scripts/session-start.py
```

脚本自动执行：CHECKPOINT 断点验证 → DEV-STATE 状态读取 → BUILD-MANIFEST 接口基线 → 护栏测试 pytest。  
输出约 30 行摘要，LLM **只需阅读输出**，不需要手动读任何 YAML / MD 文件。

- 输出包含 ❌ → **停止**，等待人工处理
- 输出全部 ✅ → 继续下方 Step 2 和 Step 4

### Step 2：声明冻结承诺
- `"以下文件本 Session 不会修改：[脚本输出的 frozen_files 列表]"`
- 如需修改冻结文件：**停止**，说明原因，等待人工解冻指令

### Step 4：读取当前模块约束
- 阅读 `.github/instructions/` 中对应模块的约束文件（LLM 需理解语义，无法脚本化）

---

## DEV-STATE.yaml 初始化

> **脚本入口（项目初始化 / Phase 重置时）**：
> ```
> python coding-instructions/scripts/scaffold.py --what dev-state --phase P0 --unit P0-U1 --name 待命名
> ```
> Schema 文件（项目初始化时生成）→ `python coding-instructions/scripts/scaffold.py --what dev-state-schema`  
> 状态修改（每步）→ `python coding-instructions/scripts/state-update.py --unit Px-Uy --status <新状态>`

---

## SESSION-CHECKPOINT.yaml 模板与快速恢复

初始化 → `python coding-instructions/scripts/scaffold.py --what session-checkpoint`  
持续更新 → `python coding-instructions/scripts/session-end.py --next-action "<下一步行动>"`（每次 Session 结束自动写入）

核心要素：`last_session` 快照 + `quick_start_checklist` 预检 + `red_flags` 停止条件

---

## BUILD-MANIFEST.md 初始化

> **脚本入口（首次初始化）**：
> ```
> python coding-instructions/scripts/scaffold.py --what build-manifest
> ```
> 追加新条目（每次 FREEZE 后）：
> ```
> python coding-instructions/scripts/build-manifest-append.py --unit Px-Uy
> ```

---

## 冷热分离架构说明

> 核心逻辑：DEV-STATE 膨胀 → Session 启动变慢 → LLM 跳过阅读 → 上下文丢失。  
> 解法：热数据（DEV-STATE）保持 < 30KB；历史数据写入 FROZEN-ARCHIVE/，不全量加载。

### 五个文件的一句话定位

| 文件 | 定位 | 读取频率 |
|------|------|---------|
| `DEV-STATE.yaml` | LLM 的工作台（只看现在） | 每步读写 |
| `BUILD-MANIFEST.md` | 接口合约（每次对账，防 LLM 推翻已定接口） | Session 启动 + FREEZE |
| `SESSION-CHECKPOINT.yaml` | 交班日志（上次做到哪） | Session 启动 |
| `DEV-STATE-SCHEMA.yaml` | 格式警察（护栏测试后台用） | 护栏测试时，人工不主动看 |
| `FROZEN-ARCHIVE/` | 档案室（不能删，但不用每次读） | Phase Gate 时归档 |
| `Px-FROZEN-SUMMARY.md` | 档案室的目录页（Phase 交付物） | PR / 审查 / 回溯时看 |

> **核心逻辑**：DEV-STATE 膨胀 → Session 启动变慢 → LLM 跳过阅读 → 上下文丢失。  
> Schema 约束 + 冷数据迁移是解法，FROZEN-ARCHIVE 是"不能删但不用每次读"内容的去处。

---

## Session 结束：自动生成 CHECKPOINT

> **脚本入口**（Session 结束前执行）：
> ```
> python coding-instructions/scripts/session-end.py --next-action "继续 Px-Uy IMPL"
> # 或附加额外事件描述：
> python coding-instructions/scripts/session-end.py --next-action "开始 Px-Uy+1 SPEC" --events "Px-Uy FREEZE 完成"
> ```
> 脚本自动完成：护栏测试运行 → 提取当前状态 → 写入 `_dev/SESSION-CHECKPOINT.yaml`。  
> 下一 Session 的 Step 0.5 将读取此文件恢复断点。  
> 若跳过此步，下一 Session 需手动补写 CHECKPOINT 或重新做完整 Resume 流程。

