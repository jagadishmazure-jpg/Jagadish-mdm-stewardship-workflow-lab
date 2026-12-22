"""Bypass / reject / absent-path tests for the approval queue."""
import pytest
from stewardship.core import (ConfirmationRequired, FourEyesViolation,
                              RoleViolation, WorkflowError)
from stewardship.data import northharvest_queue
from stewardship.evals import evaluate

def test_eval_gate_passes():
    assert evaluate()["passed"]

def test_four_eyes_proposer_cannot_approve_own():
    with pytest.raises(FourEyesViolation):
        northharvest_queue().approve("T-002", "steward-ana", "steward")

def test_four_eyes_proposer_cannot_reject_own():
    with pytest.raises(FourEyesViolation):
        northharvest_queue().reject("T-002", "steward-ana", "steward", "no")

def test_viewer_role_cannot_decide():
    with pytest.raises(RoleViolation):
        northharvest_queue().approve("T-001", "viewer-vic", "viewer")

def test_absent_role_cannot_decide():
    with pytest.raises(RoleViolation):
        northharvest_queue().approve("T-001", "someone", None)

def test_escalated_task_needs_admin():
    q = northharvest_queue()
    q.escalate("T-004", "steward-ana", "steward", "hard case")
    with pytest.raises(RoleViolation):
        q.approve("T-004", "steward-ben", "steward")

def test_split_requires_destructive_confirmation():
    with pytest.raises(ConfirmationRequired):
        northharvest_queue().approve("T-002", "admin-lee", "admin")

def test_split_with_confirmation_approved():
    q = northharvest_queue()
    t = q.approve("T-002", "admin-lee", "admin", confirm_destructive=True)
    assert t.state == "approved"

def test_rejection_without_reason_refused():
    with pytest.raises(WorkflowError):
        northharvest_queue().reject("T-001", "steward-ana", "steward", "  ")

def test_decided_task_is_final():
    q = northharvest_queue()
    q.approve("T-001", "steward-ana", "steward")
    with pytest.raises(WorkflowError):
        q.reject("T-001", "admin-lee", "admin", "changed my mind")

def test_absent_task_refused():
    with pytest.raises(WorkflowError):
        northharvest_queue().approve("T-999", "steward-ana", "steward")

def test_failed_decision_leaves_state_unchanged():
    q = northharvest_queue()
    with pytest.raises(FourEyesViolation):
        q.approve("T-002", "steward-ana", "steward")
    assert q.tasks["T-002"].state == "pending"
