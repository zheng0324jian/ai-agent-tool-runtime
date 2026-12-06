"""生成 transfer 治理链路的可复现证据。

所有工具调用只经过 `ToolRuntime.invoke`，不直接调用 handler。
输出目录：`artifacts/`（invalid / precheck / permission / approval /
approval_tamper / account_not_found / timeout 日志与 audit.json）。
"""

from __future__ import annotations

import asyncio
import json
import pathlib
import sys
import time
from dataclasses import asdict
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import tool_governance_demo as demo  # noqa: E402  (需要先把项目根加入 sys.path)

ARTIFACTS = ROOT / "artifacts"

FROM_ACCOUNT = "ACC-A-123456"
TO_ACCOUNT = "ACC-A-654321"
SMALL_ACCOUNT = "ACC-A-888888"
TRANSFER = "transfer"


def transfer_context(**overrides: Any) -> demo.ExecutionContext:
    values: dict[str, Any] = {
        "permissions": frozenset({"order:read", "refund:create", "shell:run", "transfer:execute"}),
        "allowed_tools": frozenset({"get_order", "create_refund", "run_shell", "transfer"}),
    }
    values.update(overrides)
    return demo.base_context(**values)


def show(result: demo.ToolResult) -> dict[str, Any]:
    return {
        "tool_call_id": result.tool_call_id,
        "tool_name": result.tool_name,
        "ok": result.ok,
        "action": str(result.action),
        "code": result.code,
        "content": result.content,
    }


def balances(*accounts: str) -> dict[str, float]:
    return {account: demo.ACCOUNTS[("tenant_a", account)] for account in accounts}


def restore(store: dict[tuple[str, str], float], snapshot: dict[tuple[str, str], float]) -> None:
    store.clear()
    store.update(snapshot)


def write_json(name: str, payload: Any) -> None:
    (ARTIFACTS / name).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


async def invoke(
    runtime: demo.ToolRuntime,
    tool_call_id: str,
    arguments: dict[str, Any],
    **context_overrides: Any,
) -> demo.ToolResult:
    return await runtime.invoke(
        demo.ToolCall(tool_call_id, TRANSFER, arguments),
        transfer_context(**context_overrides),
    )


async def evidence_invalid(snapshot: dict[tuple[str, str], float]) -> list[dict[str, Any]]:
    runtime, _, _ = demo.build_runtime()
    valid = {"from_account": FROM_ACCOUNT, "to_account": TO_ACCOUNT, "amount": 100.0}
    cases = [
        ("injected", {**valid, "approved": True, "user_id": "u_admin"}),
        ("malformed_account", {**valid, "from_account": "ACC-123456"}),
        ("zero_amount", {**valid, "amount": 0.0}),
        ("over_schema", {**valid, "amount": 100_000.1}),
    ]
    steps = [show(await invoke(runtime, f"call_invalid_{name}", args)) for name, args in cases]
    steps.append({"balances_after": balances(FROM_ACCOUNT, TO_ACCOUNT)})
    write_json("invalid.log", steps)
    return steps


async def evidence_precheck(snapshot: dict[tuple[str, str], float]) -> list[dict[str, Any]]:
    runtime, approvals, _ = demo.build_runtime()
    cases = [
        (
            "exceed_limit",
            {"from_account": FROM_ACCOUNT, "to_account": TO_ACCOUNT, "amount": 60_000.0},
        ),
        (
            "insufficient_balance",
            {"from_account": SMALL_ACCOUNT, "to_account": TO_ACCOUNT, "amount": 30_000.0},
        ),
    ]
    steps = []
    for name, args in cases:
        approvals.approve(f"approval_{name}", transfer_context(), TRANSFER, dict(args))
        steps.append(
            show(
                await invoke(
                    runtime, f"call_precheck_{name}", args, approval_id=f"approval_{name}"
                )
            )
        )
    steps.append({"balances_after": balances(FROM_ACCOUNT, TO_ACCOUNT, SMALL_ACCOUNT)})
    write_json("precheck.log", steps)
    return steps


async def evidence_permission(snapshot: dict[tuple[str, str], float]) -> list[dict[str, Any]]:
    runtime, approvals, _ = demo.build_runtime()
    args = {"from_account": FROM_ACCOUNT, "to_account": TO_ACCOUNT, "amount": 1_000.0}
    approvals.approve("approval_permission", transfer_context(), TRANSFER, dict(args))
    steps = [
        show(
            await invoke(
                runtime,
                "call_permission_rbac",
                args,
                permissions=frozenset({"order:read", "refund:create", "shell:run"}),
                approval_id="approval_permission",
            )
        ),
        show(
            await invoke(
                runtime,
                "call_permission_whitelist",
                args,
                allowed_tools=frozenset({"get_order", "create_refund", "run_shell"}),
                approval_id="approval_permission",
            )
        ),
        show(
            await invoke(
                runtime,
                "call_permission_plan",
                args,
                mode=demo.PermissionMode.PLAN,
                approval_id="approval_permission",
            )
        ),
        {"balances_after": balances(FROM_ACCOUNT, TO_ACCOUNT)},
    ]
    write_json("permission.log", steps)
    return steps


async def evidence_approval(
    snapshot: dict[tuple[str, str], float],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], demo.AuditSink]:
    runtime, approvals, audit = demo.build_runtime()
    args = {"from_account": FROM_ACCOUNT, "to_account": TO_ACCOUNT, "amount": 1_200.0}
    steps: list[dict[str, Any]] = []

    pending = await invoke(runtime, "call_tr_000001", args)
    steps.append(
        {
            "step": "without_approval",
            **show(pending),
            "balances": balances(FROM_ACCOUNT, TO_ACCOUNT),
        }
    )

    approvals.approve("approval_transfer", transfer_context(), TRANSFER, dict(args))
    steps.append({"step": "approved_by_user", "approval_id": "approval_transfer"})

    tampered = await invoke(
        runtime, "call_tr_000002", {**args, "amount": 9_000.0}, approval_id="approval_transfer"
    )
    tamper_steps = [{"step": "amount_tampered_after_approval", **show(tampered)}]

    executed = await invoke(runtime, "call_tr_000003", args, approval_id="approval_transfer")
    steps.append({"step": "approved_execution", **show(executed)})
    steps.append({"balances_after": balances(FROM_ACCOUNT, TO_ACCOUNT)})

    replay = await invoke(runtime, "call_tr_000004", args, approval_id="approval_transfer")
    replay_step = {"step": "approval_replay", **show(replay)}
    steps.append(replay_step)
    tamper_steps.append(replay_step)

    write_json("approval.log", steps)
    write_json("approval_tamper.log", tamper_steps)
    return steps, tamper_steps, audit


async def evidence_account_not_found(
    snapshot: dict[tuple[str, str], float],
) -> list[dict[str, Any]]:
    runtime, approvals, _ = demo.build_runtime()
    args = {"from_account": FROM_ACCOUNT, "to_account": "ACC-A-999999", "amount": 100.0}
    approvals.approve("approval_missing", transfer_context(), TRANSFER, dict(args))
    result = await invoke(runtime, "call_tr_missing", args, approval_id="approval_missing")
    steps = [show(result), {"balances_after": balances(FROM_ACCOUNT, TO_ACCOUNT)}]
    write_json("account_not_found.log", steps)
    return steps


async def evidence_timeout(
    snapshot: dict[tuple[str, str], float],
) -> tuple[list[dict[str, Any]], demo.AuditSink]:
    runtime, approvals, audit = demo.build_runtime()
    args = {"from_account": FROM_ACCOUNT, "to_account": TO_ACCOUNT, "amount": 90_000.0}
    approvals.approve("approval_timeout", transfer_context(), TRANSFER, dict(args))
    started = time.perf_counter()
    result = await invoke(runtime, "call_tr_timeout", args, approval_id="approval_timeout")
    elapsed = round(time.perf_counter() - started, 3)
    steps = [
        show(result),
        {"elapsed_seconds": elapsed},
        {"balances_after": balances(FROM_ACCOUNT, TO_ACCOUNT)},
        {"last_audit_record": asdict(audit.records[-1])},
    ]
    write_json("timeout.log", steps)
    return steps, audit


async def main() -> None:
    ARTIFACTS.mkdir(exist_ok=True)
    demo.reset_side_effects()
    snapshot = dict(demo.ACCOUNTS)

    await evidence_invalid(snapshot)
    restore(demo.ACCOUNTS, snapshot)
    await evidence_precheck(snapshot)
    restore(demo.ACCOUNTS, snapshot)
    await evidence_permission(snapshot)
    restore(demo.ACCOUNTS, snapshot)
    approval_steps, tamper_steps, approval_audit = await evidence_approval(snapshot)
    restore(demo.ACCOUNTS, snapshot)
    await evidence_account_not_found(snapshot)
    restore(demo.ACCOUNTS, snapshot)
    timeout_steps, timeout_audit = await evidence_timeout(snapshot)
    restore(demo.ACCOUNTS, snapshot)

    write_json(
        "audit.json",
        {
            "approval_flow": {
                "results": approval_steps,
                "audit_records": [asdict(record) for record in approval_audit.records],
            },
            "timeout_flow": {
                "results": timeout_steps,
                "audit_records": [asdict(record) for record in timeout_audit.records],
            },
        },
    )
    print(f"evidence written to {ARTIFACTS}")


if __name__ == "__main__":
    asyncio.run(main())
