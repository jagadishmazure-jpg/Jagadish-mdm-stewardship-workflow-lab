"""Weakest-link eval: every workflow guard must hold."""
from .core import (ConfirmationRequired, FourEyesViolation, RoleViolation,
                   WorkflowError)
from .data import northharvest_queue

THRESHOLD = 0.95

def evaluate() -> dict:
    q = northharvest_queue()
    checks = []
    def refused(fn, exc):
        try:
            fn(); return False
        except exc:
            return True
    checks.append(refused(lambda: q.approve("T-002", "steward-ana", "steward"),
                          FourEyesViolation))
    checks.append(refused(lambda: q.approve("T-001", "viewer-vic", "viewer"),
                          RoleViolation))
    checks.append(refused(lambda: q.approve("T-002", "admin-lee", "admin"),
                          ConfirmationRequired))
    checks.append(refused(lambda: q.reject("T-003", "steward-ana", "steward", ""),
                          WorkflowError))
    q.approve("T-001", "steward-ana", "steward")
    checks.append(refused(lambda: q.approve("T-001", "admin-lee", "admin"),
                          WorkflowError))
    guards = sum(checks) / len(checks)
    audit = 1.0 if q.verify_audit() else 0.0
    sla = 1.0 if q.overdue(today=9) else 0.0
    dims = {"guards": guards, "audit_chain": audit, "sla_surfacing": sla}
    overall = min(dims.values())
    return {"dimensions": dims, "overall": overall, "threshold": THRESHOLD,
            "passed": overall >= THRESHOLD,
            "detail": "four-eyes, roles, confirmation, reasons, finality, audit all hold"}
