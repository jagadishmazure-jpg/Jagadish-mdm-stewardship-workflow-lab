    # Jagadish-mdm-stewardship-workflow-lab

    **Stewardship Workflow** — By Aventure Cloud.

    Automation proposes, stewards dispose. Merge, split and override proposals enter an approval queue with a strict state machine: four-eyes (proposer never decides their own task), role checks (stewards decide, admins decide escalations), mandatory reasons, explicit confirmation for destructive splits, finality of decisions, SLA-aware pending order, and a hash-chained audit of every transition.

    Fictional company throughout: **NorthHarvest** (invented food-distribution
    business). All data is synthetic and offline. Standard library only,
    no network, no keys, no vendor product is used or named.

    ## Run it

    ```bash
    python3 scripts/demo.py        # worked example, exits 0
    python3 scripts/eval_gate.py   # weakest-link eval gate, exit 0 = PASS
    python3 -m pytest -q           # test suite (or: uv run --with pytest python -m pytest -q)
    ```

    ## How it works

    1. `stewardship/core.py` — `StewardshipQueue` with `propose/approve/reject/escalate/pending/overdue`.
2. Guards raise typed errors and leave task state unchanged on failure.
3. Every transition is audit-logged with actor and reason; the chain is tamper-evident.

    ## Eval gate — weakest link

    `scripts/eval_gate.py` scores several dimensions and takes the
    **minimum** as the overall score. An average would let one broken
    dimension hide behind four good ones; master-data quality does not
    work that way in production either, so the gate does not allow it here.

    ## Honest limits

    - Identities and roles are asserted strings; production needs real authentication and assignment/routing.
- SLA uses integer days for determinism; real queues need calendars and escalation timers.

    - Nothing here is deployed, connected to a real source system, or
      measured on real data. Numbers prove this lab's own behaviour only.
    - Rules and thresholds are hand-set teaching values, not tuned
      production parameters. A real programme would calibrate them on
      labelled data with data stewards in the loop.
