# AI Agent Tool Runtime

> 极客时间《AI Agent 全栈工程师训练营》第二章作业二：为治理框架增加“转账”工具

在课程提供的治理框架（飞书“无答案版”）上补齐 6 个 `TODO`，新增 `transfer` 工具，让一次转账完整经过：

```text
参数校验 → 业务预检 → 权限判断 → 人工审批 → 超时处理 → 结果脱敏 → 审计追踪
```

## 0. 基本信息

| 项目 | 内容 |
| --- | --- |
| 课程章节 | 第二章 Function Calling、Tool Runtime 与 MCP / 作业二 |
| 项目路径 | `D:\work\company\myself\git\ai-agent-tool-runtime` |
| Python 版本 | 3.11.0 |
| 提交日期 | 2026-12-06 |
| 技术栈 | Python 3.11、Pydantic v2、pytest |

## 1. 验收结果

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_tool_governance.py -v -k "transfer"
```

```text
5 passed in 2.14s
```

| # | 测试 | 结果 |
| --- | --- | --- |
| 1 | `test_transfer_rejects_injected_arguments_and_invalid_amount` | ✅ PASSED |
| 2 | `test_transfer_precheck_blocks_over_limit_and_insufficient_balance` | ✅ PASSED |
| 3 | `test_transfer_is_denied_without_permission_or_whitelist_and_in_plan_mode` | ✅ PASSED |
| 4 | `test_transfer_requires_approval_bound_to_arguments_and_masks_accounts` | ✅ PASSED |
| 5 | `test_transfer_timeout_is_reported_as_unknown_and_leaves_balances_untouched` | ✅ PASSED |

## 2. 快速开始

```powershell
# 1. 创建虚拟环境并安装依赖（仅首次）
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 2. 运行离线 Demo
.\.venv\Scripts\python.exe tool_governance_demo.py

# 3. 运行 transfer 验收测试
.\.venv\Scripts\python.exe -m pytest tests/test_tool_governance.py -v -k "transfer"

# 4. 重新生成治理证据（可选）
.\.venv\Scripts\python.exe scripts\generate_evidence.py
```

可选的真实模型闭环需要 `DEEPSEEK_API_KEY`，不是作业验收必需：

```powershell
$env:DEEPSEEK_API_KEY = "..."
.\.venv\Scripts\python.exe tool_governance_demo.py --agent --input "请查询订单 ord_1001 的状态"
```

## 3. 治理链路与任务对应

| 治理环节 | 由谁负责 | 实现位置（任务） |
| --- | --- | --- |
| 参数校验 | `StrictArgs` + `TransferArgs` | `TransferArgs`（任务 2） |
| 业务预检 | `transfer_precheck` | `transfer_precheck`（任务 3） |
| 权限判断 | `PermissionEngine.decide`（未改动） | 课程框架 |
| 人工审批 | `ApprovalStore` + `requires_approval` | `build_tools()`（任务 5） |
| 超时处理 | `ToolRuntime` + `asyncio.timeout` | `transfer_handler`（任务 4） |
| 结果脱敏 | `_redact` | `_redact`（任务 6） |
| 审计追踪 | `AuditSink` | 课程框架 |

六个任务的代码位置：

| 任务 | 要求 | 代码位置 |
| --- | --- | --- |
| 任务 1 | 新增 `ACCOUNTS` 模拟账户 | `ACCOUNTS` |
| 任务 2 | 定义 `TransferArgs` | `TransferArgs` |
| 任务 3 | 业务预检 | `transfer_precheck` |
| 任务 4 | 转账处理 | `transfer_handler` |
| 任务 5 | 注册 `transfer` 工具 | `build_tools()` |
| 任务 6 | 账号脱敏 | `_redact` |

## 4. 目录结构

```text
ai-agent-tool-runtime/
├─ tool_governance_demo.py          # 课程无答案版 + 6 个任务实现
├─ tests/
│  └─ test_tool_governance.py       # 课程提供的 5 个验收测试（未改动）
├─ scripts/
│  └─ generate_evidence.py          # 只通过 runtime.invoke 生成治理证据
├─ artifacts/                       # 审批 / 超时 / 脱敏 / 审计证据
├─ evidence/                        # 基线、pytest、离线 Demo 输出
├─ src/agent_runtime/               # 后续项目化重构预留
├─ docs/                            # 作业文档与交接说明
├─ pyproject.toml
├─ requirements.txt
└─ README.md
```

## 5. 关键设计决策

| 决策 | 选择 | 理由 |
| --- | --- | --- |
| 账户存储 | 内存 `dict` | 课程练习要求；测试按用例快照还原，必须可变 |
| 金额类型 | `float` | 与课程练习版 `TransferArgs` 一致 |
| 预检顺序 | 先限额、再余额 | 与作业任务 3 一致；`amount > 80000` 放行给超时分支 |
| 超时点 | 扣款前 `sleep(3.0)` | 保证 `TIMEOUT_UNKNOWN` 时余额未变 |
| 审批绑定 | 参数摘要（框架实现） | 改金额后审批自动失效 |
| 脱敏位置 | `_redact` 统一处理 | handler 返回原始账号，不重复实现脱敏 |
| 测试方式 | `runtime.invoke()` | 不绕过治理链路 |

## 6. 验收证据

| 验收项 | 证据位置 | 实际结果 |
| --- | --- | --- |
| 参数注入被拒绝 | `artifacts/invalid.log` | 额外字段 `approved` / `user_id` → `INVALID_ARGUMENT` |
| 非法账号与金额 | `artifacts/invalid.log` | `ACC-123456`、`amount=0`、`amount=100000.1` 全部拒绝 |
| 预检拦截 | `artifacts/precheck.log` | `60000` → `EXCEED_LIMIT`；`20000` 账户转 `30000` → `INSUFFICIENT_BALANCE` |
| 权限拒绝 | `artifacts/permission.log` | `PERMISSION_DENIED` / `TOOL_NOT_ALLOWED` / `PLAN_MODE_DENIED` |
| 审批前 CONFIRM | `artifacts/approval.log` | `APPROVAL_REQUIRED`，余额不变 |
| 审批后成功 | `artifacts/approval.log` | `ALLOW` / `OK`，`txn_id=000003` |
| 审批绑定参数 | `artifacts/approval_tamper.log` | 改金额后再次 `CONFIRM`；审批重放也返回 `CONFIRM` |
| 转入账户不存在 | `artifacts/account_not_found.log` | `ACCOUNT_NOT_FOUND`，余额不变 |
| 超时 unknown | `artifacts/timeout.log` | `TIMEOUT_UNKNOWN`，耗时 `2.006s`，余额不变 |
| 账号脱敏 | `artifacts/approval.log`、`artifacts/audit.json` | `ACC-A-123456` → `ACC-A-****3456` |
| 审计追踪 | `artifacts/audit.json` | decision / execution 两阶段可还原 |
| 测试报告 | `artifacts/pytest.txt` | `5 passed` |
| 基线（未实现时） | `evidence/baseline.txt` | `5 failed`，统一 `TOOL_NOT_FOUND` |

## 7. 余额变化

成功转账 `1200`（`call_tr_000003`）后：

| 账户 | 初始余额 | 转账后 |
| --- | --- | --- |
| `ACC-A-123456` | 100000.0 | 98800.0 |
| `ACC-A-654321` | 5000.0 | 6200.0 |

`90000` 超时用例执行后，双方余额保持不变：

| 账户 | 超时前 | 超时后 |
| --- | --- | --- |
| `ACC-A-123456` | 100000.0 | 100000.0 |
| `ACC-A-654321` | 5000.0 | 5000.0 |

## 8. 已知限制

- 账户余额保存在进程内存中，重启即重置，没有数据库或真实支付网关；
- 只实现单币种、同租户转账；
- 超时使用 `asyncio.sleep(3.0)` 模拟慢调用，不是真实网络超时；
- 审计写入内存 `AuditSink`，未接入持久化审计后端；
- 脱敏覆盖邮箱、Token 类字段和 `ACC-X-` 账号，不是通用 PII 识别。

## 9. 合规声明

- 未修改 `tests/test_tool_governance.py`；
- 未修改 `PermissionEngine.decide` 的任何一行；
- 所有工具调用（测试与证据脚本）均经过 `ToolRuntime.invoke`；
- `TransferArgs` 继承 `StrictArgs`，保留 `extra="forbid"`；
- 未提交 `.env`、API Key、虚拟环境或缓存。

## 10. 文档

```text
docs/HANDOFF.md                                        # 新会话交接说明
docs/chapter2/作业二-为治理框架增加转账工具/            # 作业要求、实现路线、验收清单
```

作业页：<https://u.geekbang.org/lesson/899?article=1025885>

## 许可

MIT
