"""Stewardship workflow: master-data decisions a human must own.

Automated matching proposes; stewards dispose. Tasks (merge, split,
attribute override) enter a queue and move through a strict state
machine:  pending -> approved | rejected | escalated -> approved...
Rules enforced by the queue, not by convention:
  four-eyes   - the proposer can never approve/reject their own task
  roles       - only stewards decide; only admins decide escalations
  reasons     - rejection and escalation require a written reason
  destructive - split tasks need an explicit confirmation flag
  finality    - decided tasks cannot be decided again
  audit       - every transition is hash-chained and attributable
  SLA         - pending tasks age; overdue ones surface first
"""
from __future__ import annotations
import hashlib, json
from dataclasses import dataclass, field

class WorkflowError(Exception): pass
class FourEyesViolation(WorkflowError): pass
class RoleViolation(WorkflowError): pass
class ConfirmationRequired(WorkflowError): pass

TASK_KINDS = ("merge", "split", "override")
STEWARDS = {"steward", "admin"}
SLA_DAYS = {"merge": 5, "split": 3, "override": 7}

@dataclass
class Task:
    tid: str
    kind: str
    summary: str
    proposer: str
    created_day: int
    state: str = "pending"        # pending / approved / rejected / escalated
    decided_by: str | None = None
    reason: str = ""

class StewardshipQueue:
    def __init__(self):
        self.tasks = {}
        self.audit = []
        self._seq = 0

    def _log(self, tid, actor, action, detail=""):
        prev = self.audit[-1]["hash"] if self.audit else "GENESIS"
        body = {"seq": len(self.audit), "task": tid, "actor": actor,
                "action": action, "detail": detail, "prev": prev}
        body["hash"] = hashlib.sha256(
            json.dumps(body, sort_keys=True).encode()).hexdigest()
        self.audit.append(body)

    def verify_audit(self) -> bool:
        prev = "GENESIS"
        for e in self.audit:
            if e["prev"] != prev:
                return False
            check = {k: v for k, v in e.items() if k != "hash"}
            if hashlib.sha256(json.dumps(check, sort_keys=True).encode()).hexdigest() != e["hash"]:
                return False
            prev = e["hash"]
        return True

    def propose(self, kind, summary, proposer, day=0) -> Task:
        if kind not in TASK_KINDS:
            raise WorkflowError(f"unknown task kind {kind!r}")
        if not summary.strip() or not proposer.strip():
            raise WorkflowError("summary and proposer are required")
        self._seq += 1
        task = Task(f"T-{self._seq:03d}", kind, summary, proposer, day)
        self.tasks[task.tid] = task
        self._log(task.tid, proposer, "proposed", summary)
        return task

    def _get(self, tid):
        if tid not in self.tasks:
            raise WorkflowError(f"no such task {tid}")
        return self.tasks[tid]

    def _check_decider(self, task, actor, role):
        if task.state in ("approved", "rejected"):
            raise WorkflowError(f"{task.tid} already {task.state}")
        if role not in STEWARDS:
            raise RoleViolation(f"role {role!r} may not decide stewardship tasks")
        if task.state == "escalated" and role != "admin":
            raise RoleViolation("escalated tasks require an admin")
        if actor == task.proposer:
            raise FourEyesViolation("proposer cannot decide their own task")

    def approve(self, tid, actor, role, confirm_destructive=False) -> Task:
        task = self._get(tid)
        self._check_decider(task, actor, role)
        if task.kind == "split" and not confirm_destructive:
            raise ConfirmationRequired(
                "split is destructive: pass confirm_destructive=True")
        task.state, task.decided_by = "approved", actor
        self._log(tid, actor, "approved")
        return task

    def reject(self, tid, actor, role, reason) -> Task:
        task = self._get(tid)
        self._check_decider(task, actor, role)
        if not reason or not reason.strip():
            raise WorkflowError("rejection requires a reason")
        task.state, task.decided_by, task.reason = "rejected", actor, reason
        self._log(tid, actor, "rejected", reason)
        return task

    def escalate(self, tid, actor, role, reason) -> Task:
        task = self._get(tid)
        if task.state in ("approved", "rejected"):
            raise WorkflowError(f"{task.tid} already {task.state}")
        if role not in STEWARDS:
            raise RoleViolation(f"role {role!r} may not escalate")
        if not reason or not reason.strip():
            raise WorkflowError("escalation requires a reason")
        task.state, task.reason = "escalated", reason
        self._log(tid, actor, "escalated", reason)
        return task

    def pending(self, today=0) -> list:
        """Open tasks, most overdue first (SLA-aware ordering)."""
        open_tasks = [t for t in self.tasks.values()
                      if t.state in ("pending", "escalated")]
        def overdue(t):
            return (today - t.created_day) - SLA_DAYS[t.kind]
        return sorted(open_tasks, key=overdue, reverse=True)

    def overdue(self, today=0) -> list:
        return [t for t in self.pending(today)
                if (today - t.created_day) > SLA_DAYS[t.kind]]
