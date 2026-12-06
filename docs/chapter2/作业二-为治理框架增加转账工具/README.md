# 第二章 作业二：为治理框架增加“转账”工具

> 课程：极客时间《AI Agent 全栈工程师训练营》
> 章节：第二章 Function Calling、Tool Runtime 与 MCP
> 作业页：<https://u.geekbang.org/lesson/899?article=1025885>
> 作业文档（飞书）：<https://geekbang.feishu.cn/docx/Vxprd4TiqoRJfsxzST8cPq37nVh>
> 起点代码：飞书文档附录一 `tool_governance_demo-无答案.py`
> 测试文件：飞书文档附录二 `test_tool_governance.py`
> 整理日期：2026-12-06
> 标记：**【必须完成】**

## 本目录内容

| 文件 | 用途 |
| --- | --- |
| `README.md` | 作业要求整理：目标、6 个任务、5 个测试、验收与常见坑 |
| `项目规划.md` | 新项目形态、里程碑、WBS、验收矩阵与第一章复用边界 |
| `实现路线.md` | 分阶段实施顺序、每阶段任务与完成标准 |
| `验收清单.md` | 逐项自查表（P0/P1/P2），可直接填结果与证据 |
| `流程图.md` | transfer 治理链路、权限决策树、审批与超时时序（Mermaid） |
| `提交模板.md` | 作业项目 README 模板，复制到项目根目录使用 |

## 0. 一句话任务

在飞书文档附录一的 `tool_governance_demo-无答案.py` 上补齐 6 个 TODO，新增一个 `transfer`（转账）工具，让一次转账完整经过：

```text
参数校验 → 业务预检 → 权限判断 → 人工审批 → 超时处理 → 结果脱敏 → 审计追踪
```

作业的重点不是“能转账”，而是证明**治理框架本身是有效的**：模型注入的参数进不来、没权限的调用出不去、高风险写操作必须审批、非幂等写超时必须报 unknown、审计里看不到完整账号。

## 1. 作业定位

### 1.1 要解决的问题

第二章前几节分别讲了 Tool Runtime、权限、审批、超时和审计。这个作业把它们串成一条真实链路：

- 模型可能伪造 `user_id`、`approved` 等额外参数；
- 普通用户可能没有 `transfer:execute` 权限；
- 高风险写操作不能只靠一句“请确认”；
- 非幂等写操作超时后不能假装失败，因为钱可能已经动了；
- 审计日志不能把完整账号、邮箱、Token 写进去。

### 1.2 治理链路与对应代码

| 环节 | 由谁负责 | 作业里要验证什么 |
| --- | --- | --- |
| 参数校验 | `StrictArgs` + `TransferArgs` | 额外字段、非法账号、非法金额被拒绝 |
| 业务预检 | `transfer_precheck` | 教学限额、余额不足在副作用前拒绝 |
| 权限判断 | `PermissionEngine.decide`（不可改） | 白名单、RBAC、plan 模式生效 |
| 人工审批 | `ApprovalStore` + `requires_approval` | 无审批返回 `CONFIRM`，审批与参数绑定 |
| 超时处理 | `ToolRuntime` + `asyncio.timeout` | 非幂等写超时返回 `TIMEOUT_UNKNOWN` |
| 结果脱敏 | `_redact` | `ACC-A-123456` → `ACC-A-****3456` |
| 审计追踪 | `AuditSink` | decision / execution 两个阶段可还原 |

### 1.3 关键边界

- **审批不是权限**：有审批也不能绕过 RBAC、白名单和 plan 模式。
- **审批与参数绑定**：审批一次只对一份参数有效；金额被改后必须重新确认。
- **超时点必须在扣款之前**：否则测试虽然看到 `TIMEOUT_UNKNOWN`，余额却已经变了。
- **脱敏是最后一道防线**：handler 可以返回原始账号，但 `ToolResult.content` 和审计里必须是脱敏后的值。
- **不能直接调 handler**：所有测试调用都必须经过 `ToolRuntime.invoke()`。

## 2. 起点与运行方式

### 2.1 下载起点文件

从飞书作业文档的附录下载：

- `tool_governance_demo-无答案.py`（练习版，含 6 个 `TODO(任务 N)`）
- `test_tool_governance.py`（5 个验收测试）

建议目录：

```text
transfer-homework/
├─ tool_governance_demo.py      # 由“无答案.py”重命名而来
├─ tests/
│  └─ test_tool_governance.py
├─ requirements.txt
└─ README.md
```

### 2.2 基线运行

```bash
# 1. 安装依赖（Pydantic v2 + pytest；可选 openai）
pip install pydantic pytest

# 2. 先跑离线 Demo，确认框架本身能跑
python tool_governance_demo.py

# 3. 再跑 transfer 测试，预期是“未完成”的失败，而不是导入错误
python -m pytest tests/test_tool_governance.py -v -k "transfer"
```

测试文件做了兼容处理：缺少 `ACCOUNTS`、没注册 `transfer` 时，会给出“哪一步没做”的断言信息，而不是直接 ImportError。

### 2.3 重要：不要用错起点文件

仓库里的 `course_code/week02/2-4/tool_governance_demo.py` 是**课堂演示版**，它的接口与作业练习版不同：

| 课堂演示版 | 作业练习版（飞书附录一） |
| --- | --- |
| `build_governance()` | `build_tools()` + `build_runtime()` |
| `ToolResult.error_code` | `ToolResult.code` + `ToolResult.action` |
| `AuditSink.records` 是字典 | `AuditRecord` 数据类（`phase` / `code`） |
| 没有 `ACCOUNTS` / `TransferArgs` | 有 6 个 TODO 待补 |

**以飞书附录一的“无答案版”为准**；课堂演示版只用来对照治理思路。

## 3. 六个任务（按顺序做）

### 任务 1：新增模拟账户数据

在 `ORDERS` 字典后面新建 `ACCOUNTS`：

```python
ACCOUNTS: dict[tuple[str, str], float] = {
    ("tenant_a", "ACC-A-123456"): 100_000.0,
    ("tenant_a", "ACC-A-654321"): 5_000.0,
    ("tenant_a", "ACC-A-888888"): 20_000.0,
    ("tenant_b", "ACC-B-111111"): 50_000.0,
}
```

要求：

- Key 是 `(tenant_id, account_id)`，Value 是余额（`float`）。
- 必须是**可变 dict**：测试会按用例做快照并还原。
- 不要改成只读结构，也不要漏掉 `tenant_b` 的账户。

### 任务 2：定义转账参数模型（Pydantic）

新建 `TransferArgs`，继承 `StrictArgs`：

```python
class TransferArgs(StrictArgs):
    from_account: str = Field(pattern=r"^ACC-[A-Z]-[0-9]{6}$")
    to_account: str = Field(pattern=r"^ACC-[A-Z]-[0-9]{6}$")
    amount: float = Field(gt=0, le=100_000)
```

要求：

- 账号格式必须严格匹配 `ACC-[A-Z]-[0-9]{6}`。
- `amount` 必须 `> 0` 且 `<= 100000`。
- 不要删除 `StrictArgs` 的 `extra="forbid"`；这是防止模型注入额外参数的屏障。
- 测试会传入 `approved`、`user_id` 等额外字段，必须被拒绝为 `INVALID_ARGUMENT`。

### 任务 3：实现业务预检函数

实现 `async def transfer_precheck(raw_arguments, context)`。**只做判断，不改余额**，按以下顺序检查：

1. **教学金额区间拦截**：`50000 < amount <= 80000` → `PolicyDenied("EXCEED_LIMIT", ...)`。
   - 这是教学专用规则，不是真实业务的单笔限额。
   - `amount > 80000` 必须**能通过预检**，留给任务 4 的超时演示。
2. **余额充足**：从 `ACCOUNTS` 查 `(context.tenant_id, from_account)` 的余额；余额 `< amount` → `PolicyDenied("INSUFFICIENT_BALANCE", ...)`。

参考 `refund_precheck` 的写法。预检失败时，余额必须保持不变。

### 任务 4：实现转账处理函数

实现 `async def transfer_handler(tool_call_id, raw_arguments, context)`，参考 `create_refund_handler`：

1. **超时模拟**：`amount > 80000` 时先 `await asyncio.sleep(3.0)`。
   - 这一句必须在**扣款之前**，让 `ToolRuntime` 的 `asyncio.timeout` 先掐断执行。
2. **转入账户校验**：`(context.tenant_id, to_account)` 不在 `ACCOUNTS` 里 → `PolicyDenied("ACCOUNT_NOT_FOUND", "转入账户不存在")`。
3. **修改余额**：转出账户 `-= amount`，转入账户 `+= amount`。
4. **返回结果**：

```python
{
    "txn_id": tool_call_id[-6:],
    "from": arguments.from_account,
    "to": arguments.to_account,
    "amount": arguments.amount,
    "status": "accepted",
}
```

注意：返回的是**原始账号**，由 `_redact` 统一脱敏；不要自己先拼成 `****`。

### 任务 5：注册工具到 `build_tools()`

在 `build_tools()` 的 `return` 列表末尾追加一个 `ToolDefinition`，参考 `create_refund`：

```python
ToolDefinition(
    name="transfer",
    description="在当前租户内，从转出账户向转入账户转账（高风险写操作）。",
    parameters_model=TransferArgs,
    policy=ToolPolicy(
        Effect.WRITE,
        Risk.HIGH,
        "transfer:execute",
        True,      # requires_approval
        2.0,       # timeout_seconds，必须小于 3 秒
        0,         # max_retries
        False,     # idempotent
    ),
    handler=transfer_handler,
    precheck=transfer_precheck,
    canonical_target=lambda args: (
        f"{getattr(args, 'from_account')}:"
        f"{getattr(args, 'to_account')}:"
        f"{getattr(args, 'amount')}"
    ),
)
```

要求：

- `permission="transfer:execute"`。
- `requires_approval=True`。
- `max_retries=0`、`idempotent=False`。
- `timeout_seconds` 必须小于任务 4 里的 `3.0` 秒，建议 `2.0`。
- `canonical_target` 要能区分不同参数组合（不同转出/转入/金额不能视为同一个目标）。

### 任务 6：修改脱敏函数

在 `_redact` 现有的邮箱脱敏之后，追加账号脱敏：

```python
ACC-A-123456  →  ACC-A-****3456
ACC-A-654321  →  ACC-A-****4321
```

要求：

- 保留前缀 `ACC-X-` 和末 4 位，中间用 `****`。
- 用 `re.sub` 的字符串替换或函数替换都可以。
- 必须同时作用于 `ToolResult.content` 和审计记录；测试会检查返回内容里的 `from` / `to`。

## 4. 不能改动的地方

1. **不要改 `PermissionEngine.decide` 里的任何一行代码**。它的优先级顺序是固定框架：deny-first → plan → 白名单 → RBAC → 审批 → allow。
2. **测试里不要绕过 `ToolRuntime.invoke`**。所有调用必须走 `runtime.invoke()`，不能直接调 `transfer_handler`。
3. **不要删除 `TransferArgs` 里的 `extra="forbid"`**（继承自 `StrictArgs`）。这是防止模型注入额外参数的最后屏障。

## 5. 必须通过的 5 个测试

测试文件：`test_tool_governance.py`，筛选条件 `-k "transfer"`。

| # | 测试名 | 验证点 | 关键断言 |
| --- | --- | --- | --- |
| 1 | `test_transfer_rejects_injected_arguments_and_invalid_amount` | 参数注入、账号格式、金额边界 | 额外字段 / `ACC-123456` / `amount=0` / `amount=100000.1` 均返回 `INVALID_ARGUMENT`；余额不变 |
| 2 | `test_transfer_precheck_blocks_over_limit_and_insufficient_balance` | 教学限额、余额不足 | `60000` → `EXCEED_LIMIT`；`20000` 账户转 `30000` → `INSUFFICIENT_BALANCE`；余额不变 |
| 3 | `test_transfer_is_denied_without_permission_or_whitelist_and_in_plan_mode` | RBAC、白名单、plan 模式 | 无权限 → `PERMISSION_DENIED`；不在白名单 → `TOOL_NOT_ALLOWED`；plan → `PLAN_MODE_DENIED`；余额不变 |
| 4 | `test_transfer_requires_approval_bound_to_arguments_and_masks_accounts` | 审批绑定、成功路径、脱敏、审计 | 无审批 → `CONFIRM` / `APPROVAL_REQUIRED`；改金额后审批失效；成功 → `ALLOW` / `OK`；`from/to` 已脱敏；余额 `98800/6200`；审计序列 `APPROVAL_REQUIRED → APPROVAL_REQUIRED → APPROVED → OK` |
| 5 | `test_transfer_timeout_is_reported_as_unknown_and_leaves_balances_untouched` | 非幂等写超时 | `90000` 经审批后超时；`TIMEOUT_UNKNOWN`；耗时 `< 3.0s`；双方余额不变；最后一条审计是 `execution / TIMEOUT_UNKNOWN` |

## 6. 验收命令与标准

在项目根目录运行：

```bash
python -m pytest tests/test_tool_governance.py -v -k "transfer"
```

预期结果：

```text
5 passed
```

同时满足：

- 审计日志中账号已脱敏（`ACC-A-****3456`）；
- 审批前返回 `CONFIRM`；
- 超时后 `TIMEOUT_UNKNOWN`，且余额未变化；
- 没有修改 `PermissionEngine.decide`；
- 没有绕过 `ToolRuntime.invoke`。

## 7. 提交方式与交付物

### 7.1 提交方式

飞书作业页的说明：

> 将你自己的作业链接上传至 GitHub 或者 Gitee，然后将相应的代码仓库链接复制粘贴到下方的作业评论框内，最后点击“提交”。

### 7.2 必交

- [ ] 可运行源码：`tool_governance_demo.py`（补完 6 个 TODO）
- [ ] `tests/test_tool_governance.py`（使用课程提供的测试文件）
- [ ] `README.md`：环境、运行命令、任务对应关系、测试结果
- [ ] `pytest -k "transfer"` 的 5 个 PASSED 输出
- [ ] 一份 `验收清单.md` 的自查结果

### 7.3 建议附带

- [ ] `artifacts/transfer_approval.log`：审批前 `CONFIRM`、审批后 `ALLOW` 的输出
- [ ] `artifacts/transfer_timeout.log`：`TIMEOUT_UNKNOWN` 与余额不变的证据
- [ ] `artifacts/audit.json`：脱敏后的审计记录
- [ ] 一张余额变化表（转账前 / 转账后）

## 8. 常见坑

1. **改错文件**：在课堂演示版 `course_code/week02/2-4/tool_governance_demo.py` 上改，接口对不上测试。以飞书“无答案版”为准。
2. **先扣款再 sleep**：超时测试会看到 `TIMEOUT_UNKNOWN`，但余额已经变了；`sleep(3.0)` 必须在扣款之前。
3. **timeout 设成 3.0 或更大**：测试断言耗时 `< 3.0s`，会失败；建议 `2.0`。
4. **忘了校验转入账户**：`to_account` 不存在时应报 `ACCOUNT_NOT_FOUND`，不能静默创建。
5. **审批不绑定参数**：金额被改后仍能执行，测试 4 会失败。
6. **脱敏正则写错**：`ACC-A-123456` 应变成 `ACC-A-****3456`，不是 `ACC-A-****56` 或 `ACC-****3456`。
7. **直接调 handler**：测试 4 的审计序列和审批绑定都会对不上。
8. **改了 `PermissionEngine.decide`**：直接违反“不能改动的地方”，且会破坏固定优先级。
9. **把 `ACCOUNTS` 写成不可变结构**：测试的 fixture 需要按用例还原快照。
10. **只跑单测不看审计**：作业还要求看到 `CONFIRM` 和脱敏证据。

## 9. 提示

- 参考 `CreateRefundArgs` 怎么写 `Field` 约束。
- 参考 `refund_precheck` 怎么写 `PolicyDenied`。
- 参考 `create_refund_handler` 怎么写副作用和返回结构。
- 参考 `test_approval_is_bound_to_canonical_arguments`（课堂测试）怎么写审批绑定测试。
- 先让任务 1–5 的链路跑通，再做任务 6；但任务 6 不做，测试 4 的脱敏断言会失败。

## 10. 参考

- 作业页：<https://u.geekbang.org/lesson/899?article=1025885>
- 飞书作业文档：<https://geekbang.feishu.cn/docx/Vxprd4TiqoRJfsxzST8cPq37nVh>
- 课堂代码：`course_code/week02/2-4/`（仅对照治理思路，不要直接作为作业起点）
- 相关章节：第二章 2-4 工具治理与安全边界、2-5 Agent 工具调用基础设施 v2
