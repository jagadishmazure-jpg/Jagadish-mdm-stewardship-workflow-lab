"""Fictional NorthHarvest stewardship queue fixture."""
from .core import StewardshipQueue

def northharvest_queue() -> StewardshipQueue:
    q = StewardshipQueue()
    q.propose("merge", "Merge R2 into R1 (Harvest Lane Foods duplicate)",
              proposer="matcher-bot", day=0)
    q.propose("split", "Split NH-SHARED site from Harvest East/West",
              proposer="steward-ana", day=1)
    q.propose("override", "Override city GR -> Grand Rapids for NH-CUST-0042",
              proposer="matcher-bot", day=2)
    q.propose("merge", "Merge Coastal Provisions into Harvest Lane?",
              proposer="matcher-bot", day=0)
    return q

def demo() -> str:
    q = northharvest_queue()
    lines = ["NorthHarvest stewardship queue", "=" * 44]
    q.approve("T-001", actor="steward-ana", role="steward")
    lines.append("T-001 merge approved by steward-ana (proposer was matcher-bot)")
    try:
        q.approve("T-002", actor="steward-ana", role="steward")
    except Exception as exc:
        lines.append(f"T-002 self-approval refused: {exc}")
    q.escalate("T-004", actor="steward-ana", role="steward",
               reason="Different tax ids; needs admin judgement")
    q.reject("T-004", actor="admin-lee", role="admin",
             reason="Conflicting tax ids TAX-100 vs TAX-900")
    lines.append("T-004 escalated, then rejected by admin with reason")
    lines.append(f"Pending on day 9 (SLA order): "
                 f"{[t.tid for t in q.pending(today=9)]}")
    lines.append(f"Overdue on day 9: {[t.tid for t in q.overdue(today=9)]}")
    lines.append(f"Audit entries: {len(q.audit)}, chain valid: {q.verify_audit()}")
    return "\n".join(lines)
