import pytest
from stewardship.core import StewardshipQueue, WorkflowError
from stewardship.data import northharvest_queue, demo

def test_propose_creates_pending_task():
    q = northharvest_queue()
    assert q.tasks["T-001"].state == "pending" and len(q.tasks) == 4

def test_steward_approves_bot_proposal():
    q = northharvest_queue()
    t = q.approve("T-001", "steward-ana", "steward")
    assert t.state == "approved" and t.decided_by == "steward-ana"

def test_reject_records_reason():
    q = northharvest_queue()
    t = q.reject("T-003", "steward-ana", "steward", "Source already corrected")
    assert t.state == "rejected" and "corrected" in t.reason

def test_escalate_then_admin_decides():
    q = northharvest_queue()
    q.escalate("T-004", "steward-ana", "steward", "Tax id conflict")
    assert q.tasks["T-004"].state == "escalated"
    assert q.reject("T-004", "admin-lee", "admin", "Different entities").state == "rejected"

def test_pending_sorted_most_overdue_first():
    q = northharvest_queue()
    pending = q.pending(today=9)
    assert pending[0].tid in ("T-002", "T-001", "T-004")

def test_overdue_uses_per_kind_sla():
    q = StewardshipQueue()
    q.propose("split", "s", "bot", day=0)      # SLA 3
    q.propose("override", "o", "bot", day=0)   # SLA 7
    assert [t.kind for t in q.overdue(today=5)] == ["split"]

def test_audit_chain_valid_and_complete():
    q = northharvest_queue()
    q.approve("T-001", "steward-ana", "steward")
    assert q.verify_audit() and len(q.audit) == 5

def test_audit_tampering_detected():
    q = northharvest_queue()
    q.audit[0]["actor"] = "mallory"
    assert q.verify_audit() is False

def test_unknown_kind_rejected():
    with pytest.raises(WorkflowError):
        StewardshipQueue().propose("delete-everything", "x", "bot")

def test_demo_runs():
    out = demo(); assert "stewardship queue" in out and "chain valid: True" in out
