# AI Agent Tool Runtime

> 极客时间《AI Agent 全栈工程师训练营》第二章作业二：为治理框架增加“转账”工具

本仓库用于第二章 **Tool Runtime / 工具治理** 作业。当前处于**工程初始化**阶段，作业代码与课程测试尚未导入。

## 目标

在课程提供的 `tool_governance_demo.py` 上补齐 `transfer` 工具，跑通完整治理链路：

```text
参数校验 → 业务预检 → 权限判断 → 人工审批 → 超时处理 → 结果脱敏 → 审计追踪
```

最终验收：

```bash
python -m pytest tests/test_tool_governance.py -v -k "transfer"
```

预期 `5 passed`。

## 当前状态

- [x] 仓库初始化、MIT License、Python 工程配置
- [x] 导入课程“无答案版”与 `test_tool_governance.py`
- [ ] 完成任务 1–6
- [ ] 5 个 transfer 测试通过
- [ ] 证据与 README 完成，提交作业链接

## 快速开始（代码导入后）

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"

python tool_governance_demo.py
python -m pytest tests/test_tool_governance.py -v -k "transfer"
```

## 目录结构

```text
ai-agent-tool-runtime/
├─ tool_governance_demo.py          # 课程无答案版（待导入）
├─ tests/
│  └─ test_tool_governance.py       # 课程 5 个测试（待导入）
├─ src/agent_runtime/               # 后续项目化重构预留
├─ docs/
│  └─ chapter2/                     # 第二章作业文档
├─ evidence/                        # 测试与演示证据
├─ pyproject.toml
├─ requirements.txt
└─ README.md
```

## 与第一章的关系

第一章项目 `ai-agent-llm-gateway` 保持独立，作为模型访问层。**第二章作业二不依赖它**；后续要做 Agent Loop 时，再通过 HTTP 接入。

第一章网关目前只支持普通对话，不支持 `tools` / `tool_calls`；如果后续要跑真正的工具调用 Agent Loop，需要先在网关侧扩展 tool calling。

## 文档

第二章作业文档放在：

```text
docs/chapter2/作业二-为治理框架增加转账工具/
```

新会话交接说明（冷启动先读）：

```text
docs/HANDOFF.md
```

## 许可

MIT
