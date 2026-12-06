# 新会话交接说明

> 项目：`ai-agent-tool-runtime`
> 阶段：第二章作业二 · **M2–M6 已完成，5 个 transfer 测试通过，待提交**
> 更新日期：2026-12-06
> 用途：在全新会话中冷启动；读完本文即可继续，不需要翻之前的聊天记录。

## 0. 一句话任务

在 `tool_governance_demo.py` 里补齐 6 个 `TODO(任务 N)`，新增 `transfer` 工具，让课程提供的 5 个 transfer 测试全部通过。

作业重点是**治理链路**，不是“能转账”：

```text
参数校验 → 业务预检 → 权限判断 → 人工审批 → 超时处理 → 结果脱敏 → 审计追踪
```

## 1. 工作目录与环境

| 项 | 值 |
| --- | --- |
| 本地目录 | `D:\work\company\myself\git\ai-agent-tool-runtime` |
| GitHub | <https://github.com/zheng0324jian/ai-agent-tool-runtime> |
| 当前分支 | `main`（跟踪 `origin/main`） |
| 当前提交 | `feat: 完成第二章作业二 transfer 工具与治理验收证据`（哈希见 `git log -1`） |
| Python | 3.11.0 |
| 虚拟环境 | `.venv` 已创建并安装依赖 |
| 已安装 | pydantic 2.14.4、pytest 9.2.0 |

### 常用命令

```powershell
# 进入项目
cd D:\work\company\myself\git\ai-agent-tool-runtime

# 如果新会话没有激活环境
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 运行离线 Demo
.\.venv\Scripts\python.exe tool_governance_demo.py

# 运行 5 个验收测试
.\.venv\Scripts\python.exe -m pytest tests/test_tool_governance.py -v -k "transfer"
```

## 2. 新会话先读什么

按顺序读，不要一上来改代码：

1. **本文** `docs/HANDOFF.md`
2. `README.md`：项目简介与当前状态
3. `docs/chapter2/作业二-为治理框架增加转账工具/README.md`：作业要求、6 个任务、5 个测试
4. `docs/chapter2/作业二-为治理框架增加转账工具/实现路线.md`：M2–M6 的具体步骤
5. `docs/chapter2/作业二-为治理框架增加转账工具/验收清单.md`：交付前逐项自查

## 3. 当前状态

### 已完成

- [x] 新仓库初始化（MIT、pyproject、requirements、`.gitignore`）
- [x] 课程作业文档已复制到 `docs/chapter2/作业二-为治理框架增加转账工具/`
- [x] 飞书“无答案版”已导入为根目录 `tool_governance_demo.py`
- [x] 课程测试已导入为 `tests/test_tool_governance.py`
- [x] 离线 Demo 可运行
- [x] 基线测试已记录到 `evidence/baseline.txt`
- [x] 初始两次提交已推送 `main`
- [x] M2：任务 1–2（`ACCOUNTS`、`TransferArgs`）
- [x] M3：任务 3（`transfer_precheck`）
- [x] M4：任务 4（`transfer_handler`）
- [x] M5：任务 5（注册 `transfer`）
- [x] M6：任务 6（`_redact` 账号脱敏）
- [x] 5 个 transfer 测试全部通过（`5 passed`）
- [x] 治理证据：`artifacts/`（审批、超时、脱敏、审计）
- [x] 最终 `README.md` 已按提交模板完成

### 待完成

- [ ] 按 `验收清单.md` 完成最终自查
- [ ] 本地提交并推送 `main`
- [ ] 把仓库链接提交到作业页

## 4. 测试结果

M1 基线（未实现时）5 个测试**全部失败**，统一为 `TOOL_NOT_FOUND`，这是预期基线，完整输出保留在 `evidence/baseline.txt`。

实现完成后当前结果：

```text
5 passed in 2.14s
```

最新输出见 `evidence/transfer-tests.txt` 与 `artifacts/pytest.txt`。

## 5. 文件地图

| 文件 | 作用 | 是否可改 |
| --- | --- | --- |
| `tool_governance_demo.py` | 唯一需要实现的文件，含 6 个 `TODO(任务 N)` | 是（只补 TODO） |
| `tests/test_tool_governance.py` | 课程提供的 5 个验收测试 | **不要改** |
| `docs/chapter2/.../README.md` | 作业要求、5 个测试说明 | 只读 |
| `docs/chapter2/.../实现路线.md` | 分阶段实施路线 | 只读 |
| `docs/chapter2/.../验收清单.md` | 交付自查表 | 完成后填写 |
| `docs/chapter2/.../提交模板.md` | 根目录 README 模板 | 可复制 |
| `evidence/` | 基线、测试、演示证据 | 可新增 |

## 6. 6 个任务速览

| 任务 | 要做什么 | 关键点 |
| --- | --- | --- |
| 1 | 新增 `ACCOUNTS` | 4 个账户；必须是可变 `dict` |
| 2 | 定义 `TransferArgs` | 账号正则 `^ACC-[A-Z]-[0-9]{6}$`；`amount` `gt=0, le=100000` |
| 3 | `transfer_precheck` | `50000 < amount <= 80000` → `EXCEED_LIMIT`；余额不足 → `INSUFFICIENT_BALANCE` |
| 4 | `transfer_handler` | `amount > 80000` 先 `sleep(3.0)`；必须在扣款前；转入账户不存在 → `ACCOUNT_NOT_FOUND` |
| 5 | 注册 `transfer` | `transfer:execute`；需审批；`timeout_seconds=2.0`；`max_retries=0`；非幂等 |
| 6 | `_redact` 账号脱敏 | `ACC-A-123456` → `ACC-A-****3456` |

### 账户初始余额

```text
tenant_a / ACC-A-123456 = 100000.0
tenant_a / ACC-A-654321 =   5000.0
tenant_a / ACC-A-888888 =  20000.0
tenant_b / ACC-B-111111 =  50000.0
```

### 任务 5 的 policy 建议

```python
ToolPolicy(
    Effect.WRITE,
    Risk.HIGH,
    "transfer:execute",
    True,      # requires_approval
    2.0,       # timeout_seconds，必须 < 3.0
    0,         # max_retries
    False,     # idempotent
)
```

## 7. 三条不能改动的地方

1. **不要改 `PermissionEngine.decide`** 的任何一行。它的优先级顺序是固定框架。
2. **测试里不要绕过 `ToolRuntime.invoke`**。所有调用必须走 `runtime.invoke()`，不能直接调 `transfer_handler`。
3. **不要删除 `TransferArgs` 的 `extra="forbid"`**（继承自 `StrictArgs`），它是防注入的最后屏障。

## 8. 5 个必过测试

```text
test_transfer_rejects_injected_arguments_and_invalid_amount
test_transfer_precheck_blocks_over_limit_and_insufficient_balance
test_transfer_is_denied_without_permission_or_whitelist_and_in_plan_mode
test_transfer_requires_approval_bound_to_arguments_and_masks_accounts
test_transfer_timeout_is_reported_as_unknown_and_leaves_balances_untouched
```

验收命令：

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_tool_governance.py -v -k "transfer"
```

预期：

```text
5 passed
```

## 9. 最容易踩的坑

1. **用错起点文件**：不要用学习仓库里的 `course_code/week02/2-4/tool_governance_demo.py`（课堂演示版，接口不同）。本项目根目录的 `tool_governance_demo.py` 才是飞书“无答案版”。
2. **`sleep(3.0)` 放在扣款后**：超时测试会看到 `TIMEOUT_UNKNOWN`，但余额已经变了。必须放在扣款前。
3. **`timeout_seconds` 设成 3.0 或更大**：测试要求耗时 `< 3.0s`；用 `2.0`。
4. **忘记校验转入账户**：`to_account` 不存在时应报 `ACCOUNT_NOT_FOUND`。
5. **审批不绑定参数**：改金额后复用同一审批必须再次 `CONFIRM`。
6. **脱敏格式错**：`ACC-A-123456` → `ACC-A-****3456`，保留前缀和末 4 位。
7. **直接调 handler**：测试 4 的审计序列和审批绑定都会对不上。
8. **改了 `PermissionEngine.decide`**：直接违反“不能改动的地方”。
9. **把 `ACCOUNTS` 改成不可变结构**：测试 fixture 需要按用例还原快照。
10. **只跑单测不看审计**：作业还要求看到 `CONFIRM` 和脱敏证据。

## 10. 下一步（提交）

实现与证据已完成，剩余工作是交付：

1. 跑一次完整验收：

   ```powershell
   .\.venv\Scripts\python.exe -m pytest tests/test_tool_governance.py -v -k "transfer"
   ```

2. 如需重新生成证据：

   ```powershell
   .\.venv\Scripts\python.exe scripts\generate_evidence.py
   ```

3. 按 `验收清单.md` 完成最终自查。
4. `git add` / `commit` / `push` 到 `main`。
5. 把仓库链接粘贴到作业页并点击“提交”。

不要再改动 `tests/test_tool_governance.py`、`PermissionEngine.decide`，也不要绕过 `ToolRuntime.invoke`。

## 11. 本项目不做什么

- 不修改第一章项目 `ai-agent-llm-gateway`；
- 不做 Agent Loop / MCP Host；
- 不扩展网关 tool calling；
- 不引入 FastAPI / 数据库 / 前端；
- 不把代码写进学习仓库 `ai-agent-fullstack-training`。

## 12. 新会话开场提示（可直接复制）

```text
你在 D:\work\company\myself\git\ai-agent-tool-runtime 项目。
这是极客时间第二章作业二：为治理框架增加“转账”工具。

请先读 docs/HANDOFF.md，再读 docs/chapter2/作业二-为治理框架增加转账工具/README.md 和 实现路线.md。
当前处于 M1 基线完成、准备进入 M2 的状态。
不要改 tests/test_tool_governance.py，不要改 PermissionEngine.decide，不要绕过 ToolRuntime.invoke。
下一步：完成任务 1（ACCOUNTS）和任务 2（TransferArgs），然后按实现路线继续。
```

## 13. 来源与参考

- 作业页：<https://u.geekbang.org/lesson/899?article=1025885>
- 飞书作业文档：<https://geekbang.feishu.cn/docx/Vxprd4TiqoRJfsxzST8cPq37nVh>
- 起点文件：飞书附录一 `tool_governance_demo-无答案.py`（已导入本项目）
- 测试文件：飞书附录二 `test_tool_governance.py`（已导入本项目）

飞书只用于最初下载附件；本项目运行不依赖飞书。
