---
sidebar_position: 3
title: "Curator"
description: "故障关闭的技能清单、审计、审批计划与受限执行"
---

# Curator

Curator 是 Hermes 的故障关闭技能维护层。它不会自动归档、批量清理、合并或改写技能。完整流程固定为：

1. 从所有配置来源建立带来源限定的规范技能清单；
2. 生成只读审计；
3. 生成确定性的审批计划；
4. 操作者明确选择一个动作后，重新验证、备份并执行。

## 安全默认值

```yaml
curator:
  enabled: false
  require_approval: true
  allow_terminal: false
  max_actions_per_run: 1
  max_archives_per_run: 0
  first_run_archive_block: true
  stale_after_days: 30
  archive_after_days: 9999
  prune_builtins: false
  allowlist: []
```

空白 `allowlist` 不产生可执行候选。归档建议可以出现在报告中，但当前版本禁止执行归档。`auto_apply`、`unsafe_auto_apply`、终端权限或更高归档额度都不能扩大执行边界。捆绑、Hub、外部、插件、固定、cron 引用、保护名称/前缀、拒绝列表、冲突、格式错误或来源不确定的技能均不可执行。

`HERMES_CURATOR_ENABLED=0` 是环境级紧急停止开关，并会阻止已有计划的执行。

## 规范清单

```bash
hermes curator inventory
hermes curator inventory --json
hermes curator inventory --json --output /tmp/inventory.json
```

清单使用 `local:custom/my-skill` 这类稳定 ID，并记录来源、所有权、来源证明、内容哈希、别名、冲突、保护状态、cron 引用和各来源健康状态。生命周期资格要求恰好一个现有原始用量来源键；零个或多个匹配别名都会故障关闭，不增加计数也不写迁移。该命令只读；显式 `--output` 只写指定报告且拒绝覆盖。

## 审计与计划

```bash
hermes curator audit [--json] [--write]
hermes curator plan [--json] [--write]
```

不带 `--write` 时，两者均为纯只读操作：不会补写 usage、更新 Curator 状态、创建备份、写日志或修改技能。`--write` 在 `~/.hermes/logs/curator/` 下创建唯一目录，绝不覆盖已有文件。

计划动作绑定规范 ID、技能内容哈希、唯一 usage 键及完整记录指纹、配置和 profile 范围指纹、完整动作/计划摘要、当前与目标状态以及风险和回滚说明。动作中不包含私有绝对路径。

## 明确且受限的执行

```bash
hermes curator apply \
  --plan ~/.hermes/logs/curator/<plan-id>/PLAN.json \
  --action-id action:<64位十六进制摘要>
```

不提供动作 ID 是合法空操作；多于一个动作会被拒绝。写入前会重新验证严格 schema、摘要、profile 范围、当前配置与停止开关、最新规范清单、内容和 usage 指纹、候选资格、真实路径与符号链接安全、动作数量/类型以及可读且非空的备份。

usage 写入持有锁并采用原子替换和写后比较。任何失败都会恢复执行前的精确字节并报告回滚状态。

当前唯一可执行动作：

- `mark_stale`：`active → stale`
- `reactivate`：`stale → active`

归档仅用于报告，归档执行被禁用。旧的 `hermes curator archive` 与 `hermes curator prune` 命令会故障关闭，并提示使用 plan/apply。

## 调度行为

启用 Curator 且时间间隔及实际测量的空闲条件均满足时，CLI/gateway 仅写审批计划，不应用动作，也不调用历史 LLM 合并流程。未知空闲时间不会被当作无限空闲。首次观察可只写调度元数据，以等待完整间隔；手动 audit/plan 始终保持纯只读。

```bash
hermes curator run
hermes curator run --dry-run
```

两种形式都只生成计划和审批计划。保留 `--dry-run` 仅为 CLI 兼容性。

## 策略、备份与恢复

```bash
hermes curator status
hermes curator pause
hermes curator resume
hermes curator pin <skill>
hermes curator unpin <skill>
hermes curator adopt <skill>
hermes curator list-unmanaged
hermes curator backup
hermes curator rollback --list
hermes curator restore <legacy-archived-skill>
```

apply 要求备份启用。备份位于 `~/.hermes/skills/.curator_backups/`，必须包含 manifest 和非空的 `skills.tar.gz`；创建或验证失败时会在 usage 变更前拒绝执行。

```yaml
curator:
  backup:
    enabled: true
    keep: 5
```

Curator 默认禁用。保持 `curator.enabled: false` 可停止计划调度，但仍可使用只读 inventory、audit 和 plan 命令。
