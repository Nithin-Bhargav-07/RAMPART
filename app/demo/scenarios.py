"""Deterministic catalog of the 7 prepared RAMPART demonstration scenarios."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass(frozen=True)
class WalkthroughStep:
    """Single guided presentation step for a scenario."""

    step_number: int
    title: str
    route: str
    page_label: str
    talking_point: str
    what_to_highlight: str


@dataclass(frozen=True)
class DemoScenarioDefinition:
    """Metadata and presentation guide for a prepared demo scenario."""

    scenario_id: str
    title: str
    short_label: str
    category: str
    description: str
    expected_outcome: str
    application_areas: List[str]
    primary_rollout_id: Optional[str] = None
    walkthrough_steps: List[WalkthroughStep] = field(default_factory=list)


DEMO_SCENARIOS: List[DemoScenarioDefinition] = [
    DemoScenarioDefinition(
        scenario_id="healthy_canary",
        title="Healthy Canary Rollout",
        short_label="Healthy Canary",
        category="Normal Operations",
        description=(
            "A 10% canary rollout of one-click checkout in production with adequate control "
            "and treatment sample counts, healthy error rates, and normal p95 latency."
        ),
        expected_outcome="Gate READY, Guard HEALTHY (CONTINUE), and clean simulated provenance.",
        application_areas=[
            "Command Center",
            "Rollouts",
            "Rollout Detail",
            "Gate",
            "Guard",
            "Chronicle",
        ],
        primary_rollout_id="demo-rollout-healthy-canary",
        walkthrough_steps=[
            WalkthroughStep(
                step_number=1,
                title="Command Center Overview",
                route="/app",
                page_label="Command Center",
                talking_point="Show 1 active simulated canary rollout with zero attention findings and healthy integration status.",
                what_to_highlight="DEMO MODE banner, Summary Cards, and Rollouts Table provenance badge.",
            ),
            WalkthroughStep(
                step_number=2,
                title="Rollout Detail & Allocation",
                route="/app/rollouts/demo-rollout-healthy-canary",
                page_label="Rollout Detail",
                talking_point="Inspect the 90% control / 10% treatment allocation and Flagsmith snapshot context.",
                what_to_highlight="Demo Provenance banner, Gate READY status, and Guard HEALTHY telemetry.",
            ),
            WalkthroughStep(
                step_number=3,
                title="Gate Pre-Rollout Verification",
                route="/app/gate?rollout=demo-rollout-healthy-canary",
                page_label="Gate",
                talking_point="Verify that all 6 failure policy simulations and telemetry readiness checks passed before activation.",
                what_to_highlight="READY decision and SIMULATED scenario verification.",
            ),
            WalkthroughStep(
                step_number=4,
                title="Guard Risk Evaluation",
                route="/app/guard",
                page_label="Guard",
                talking_point="Review deterministic error rate and p95 latency comparisons across 5,000 total samples.",
                what_to_highlight="CONTINUE recommendation and zero triggered rules.",
            ),
            WalkthroughStep(
                step_number=5,
                title="Chronicle Audit Trail",
                route="/app/chronicle",
                page_label="Chronicle",
                talking_point="Confirm tamper-evident SHA-256 hash-chained events for Gate, activation, and Guard.",
                what_to_highlight="SIMULATED evidence badges and Stream Integrity verification.",
            ),
        ],
    ),
    DemoScenarioDefinition(
        scenario_id="critical_incident",
        title="Critical Rollout Incident",
        short_label="Critical Incident",
        category="Incident Response",
        description=(
            "A 20% payment routing rollout experiencing a severe treatment error rate spike "
            "(6.80% vs 0.50% control) and latency degradation across two consecutive windows."
        ),
        expected_outcome="Guard CRITICAL (ROLLBACK_RECOMMENDED), Critical Attention Queue entry, assigned investigation, and Chronicle audit trail.",
        application_areas=[
            "Command Center",
            "Attention Queue",
            "Rollout Detail",
            "Guard",
            "Chronicle",
        ],
        primary_rollout_id="demo-rollout-critical-incident",
        walkthrough_steps=[
            WalkthroughStep(
                step_number=1,
                title="Critical Attention Queue",
                route="/app",
                page_label="Command Center",
                talking_point="Point out the Critical Attention Queue alert and Needs Attention count immediately surfacing the regression.",
                what_to_highlight="CRITICAL finding card, assigned demo SRE operator, and ROLLBACK_RECOMMENDED advisory.",
            ),
            WalkthroughStep(
                step_number=2,
                title="Incident & Investigation Detail",
                route="/app/rollouts/demo-rollout-critical-incident",
                page_label="Rollout Detail",
                talking_point="Examine the consecutive breach progression, exact triggered rules, and operator triage notes.",
                what_to_highlight="TriggeredRule breakdown (error_rate & latency_p95) and Investigation timeline.",
            ),
            WalkthroughStep(
                step_number=3,
                title="Guard Assessment & Policy",
                route="/app/guard",
                page_label="Guard",
                talking_point="Show how hysteresis required 2 consecutive breaches before escalating from AT_RISK to CRITICAL.",
                what_to_highlight="Consecutive breaches = 2 and advisory ROLLBACK_RECOMMENDED (no automatic flag mutation).",
            ),
            WalkthroughStep(
                step_number=4,
                title="Chronicle Incident Timeline",
                route="/app/chronicle",
                page_label="Chronicle",
                talking_point="Walk through the chronological sequence from healthy activation to breach, incident creation, and operator assignment.",
                what_to_highlight="Hash-chained incident events and SIMULATED/OPERATOR_RECORDED provenance.",
            ),
        ],
    ),
    DemoScenarioDefinition(
        scenario_id="gate_blocked",
        title="Pre-rollout Readiness / Gate Blocked",
        short_label="Gate Blocked",
        category="Pre-Deployment Safety",
        description=(
            "A proposed 15% dynamic pricing rollout blocked by Gate before activation due to "
            "missing latency_p95 telemetry and unverified error_rate metric mapping."
        ),
        expected_outcome="Gate BLOCKED with explicit blocking reasons; rollout remains in GATE_EVALUATED and never enters production.",
        application_areas=[
            "Command Center",
            "Rollouts",
            "Gate",
            "Rollout Detail",
            "Chronicle",
        ],
        primary_rollout_id="demo-rollout-gate-blocked",
        walkthrough_steps=[
            WalkthroughStep(
                step_number=1,
                title="Blocked Rollout Status",
                route="/app/rollouts",
                page_label="Rollouts",
                talking_point="Show that dynamic_pricing_ml_v3 is held in GATE_EVALUATED with a BLOCKED Gate badge.",
                what_to_highlight="Zero active production exposure because Gate prevented activation.",
            ),
            WalkthroughStep(
                step_number=2,
                title="Gate Blocking Reasons",
                route="/app/gate?rollout=demo-rollout-gate-blocked",
                page_label="Gate",
                talking_point="Inspect the exact monitoring readiness failures: missing latency_p95 and unverified error_rate mapping.",
                what_to_highlight="BLOCKED banner and Monitoring Readiness breakdown.",
            ),
            WalkthroughStep(
                step_number=3,
                title="Chronicle Gate Record",
                route="/app/chronicle",
                page_label="Chronicle",
                talking_point="Confirm the blocked Gate decision is permanently audited in Chronicle.",
                what_to_highlight="GATE_ASSESSMENT_BLOCKED event.",
            ),
        ],
    ),
    DemoScenarioDefinition(
        scenario_id="insufficient_evidence",
        title="Insufficient Telemetry Evidence",
        short_label="Insufficient Evidence",
        category="Evidence Integrity",
        description=(
            "A 5% AI search reranker rollout with only 12 treatment samples—below the minimum "
            "100-sample policy threshold required for statistical safety decisions."
        ),
        expected_outcome="Guard returns INSUFFICIENT_EVIDENCE and refuses to report HEALTHY.",
        application_areas=[
            "Command Center",
            "Rollout Detail",
            "Guard",
            "Chronicle",
        ],
        primary_rollout_id="demo-rollout-insufficient-evidence",
        walkthrough_steps=[
            WalkthroughStep(
                step_number=1,
                title="Command Center Isolation",
                route="/app",
                page_label="Command Center",
                talking_point="Show that low-volume rollouts are surfaced transparently instead of being falsely marked healthy.",
                what_to_highlight="INSUFFICIENT_EVIDENCE status in Rollouts Table and Attention Queue.",
            ),
            WalkthroughStep(
                step_number=2,
                title="Guard Evidence Precedence",
                route="/app/guard",
                page_label="Guard",
                talking_point="Demonstrate RAMPART's evidence precedence rule: 12 treatment samples < 100 minimum yields INSUFFICIENT_EVIDENCE.",
                what_to_highlight="EvidenceQuality = INSUFFICIENT and exact sample count explanation.",
            ),
            WalkthroughStep(
                step_number=3,
                title="Chronicle Audit",
                route="/app/chronicle",
                page_label="Chronicle",
                talking_point="Verify GUARD_EVIDENCE_INSUFFICIENT is recorded in Chronicle.",
                what_to_highlight="GUARD_EVIDENCE_INSUFFICIENT event.",
            ),
        ],
    ),
    DemoScenarioDefinition(
        scenario_id="governance_accountability",
        title="Governance and Accountability",
        short_label="Governance",
        category="Audit & Compliance",
        description=(
            "Demonstrates multi-team demo user roles, rollout ownership, explicit lifecycle "
            "transitions (Draft -> Gate -> Active -> Paused -> Active), approval history, and audit attribution."
        ),
        expected_outcome="Full lifecycle attribution across 4 demo users with tamper-evident Chronicle verification.",
        application_areas=[
            "Rollout Detail",
            "Chronicle",
            "Settings",
            "Command Center",
        ],
        primary_rollout_id="demo-rollout-governance",
        walkthrough_steps=[
            WalkthroughStep(
                step_number=1,
                title="Rollout Lifecycle & Approvals",
                route="/app/rollouts/demo-rollout-governance",
                page_label="Rollout Detail",
                talking_point="Review the 4-stage lifecycle transition log with distinct demo team actors and approval reasons.",
                what_to_highlight="Lifecycle Transitions table and resolved compliance investigation.",
            ),
            WalkthroughStep(
                step_number=2,
                title="Chronicle Integrity Verification",
                route="/app/chronicle",
                page_label="Chronicle",
                talking_point="Run 'Verify Integrity' on Chronicle to prove SHA-256 hash chain continuity across operator & system events.",
                what_to_highlight="OPERATOR_RECORDED vs SYSTEM_GENERATED vs SIMULATED evidence kinds.",
            ),
            WalkthroughStep(
                step_number=3,
                title="Demo Team & Settings",
                route="/app/settings",
                page_label="Settings",
                talking_point="Show simulated integration status and demo team roster (explicitly marked as synthetic demo users).",
                what_to_highlight="Demo Mode lock on external integration mutations.",
            ),
        ],
    ),
    DemoScenarioDefinition(
        scenario_id="completed_rollout",
        title="Successfully Completed Rollout",
        short_label="Completed Rollout",
        category="Lifecycle Completion",
        description=(
            "A fully completed rollout of modern_cart_drawer at 100% treatment with complete "
            "lifecycle history, final healthy Guard assessment, and archived Chronicle evidence."
        ),
        expected_outcome="COMPLETED lifecycle status, final HEALTHY safety record, and full historical traceability.",
        application_areas=[
            "Rollouts",
            "Rollout Detail",
            "Chronicle",
            "Command Center",
        ],
        primary_rollout_id="demo-rollout-completed",
        walkthrough_steps=[
            WalkthroughStep(
                step_number=1,
                title="Completed Rollouts View",
                route="/app/rollouts",
                page_label="Rollouts",
                talking_point="Filter or inspect completed rollouts with preserved final Gate and Guard outcomes.",
                what_to_highlight="COMPLETED status badge and DEMO provenance.",
            ),
            WalkthroughStep(
                step_number=2,
                title="Full Lifecycle History",
                route="/app/rollouts/demo-rollout-completed",
                page_label="Rollout Detail",
                talking_point="Walk through the complete Draft -> Gate -> Active -> Completed transition chain and final 24,500-sample assessment.",
                what_to_highlight="Final HEALTHY Guard assessment and complete lifecycle audit.",
            ),
            WalkthroughStep(
                step_number=3,
                title="Chronicle Historical Archive",
                route="/app/chronicle",
                page_label="Chronicle",
                talking_point="Confirm end-to-end auditability after rollout completion.",
                what_to_highlight="ROLLOUT_COMPLETED event and verified hash chain.",
            ),
        ],
    ),
    DemoScenarioDefinition(
        scenario_id="multiple_active",
        title="Multiple Active Rollouts",
        short_label="Multiple Active",
        category="Fleet Operations",
        description=(
            "Four simultaneous active rollouts across Payments, Discovery, Fulfillment, and Frontend "
            "teams showing mixed HEALTHY, AT_RISK, CRITICAL, and INSUFFICIENT_EVIDENCE states."
        ),
        expected_outcome="Rich Command Center summary, prioritized Attention Queue, and multi-team rollout fleet view.",
        application_areas=[
            "Command Center",
            "Attention Queue",
            "Rollouts",
            "Rollout Detail",
            "Guard",
            "Chronicle",
        ],
        primary_rollout_id="demo-rollout-multi-critical",
        walkthrough_steps=[
            WalkthroughStep(
                step_number=1,
                title="Fleet Command Center",
                route="/app",
                page_label="Command Center",
                talking_point="Demonstrate fleet-wide triage: 4 active simulated rollouts, prioritized Critical & At-Risk Attention Queue.",
                what_to_highlight="Summary Cards breakdown and multi-item Attention Queue.",
            ),
            WalkthroughStep(
                step_number=2,
                title="Rollouts Fleet Table",
                route="/app/rollouts",
                page_label="Rollouts",
                talking_point="Compare allocation percentages (5% to 25%) and health statuses across teams in one table.",
                what_to_highlight="Mixed HEALTHY, AT_RISK, CRITICAL, and INSUFFICIENT_EVIDENCE badges.",
            ),
            WalkthroughStep(
                step_number=3,
                title="Drill into Critical Finding",
                route="/app/rollouts/demo-rollout-multi-critical",
                page_label="Rollout Detail",
                talking_point="Drill down into inventory_reserve_sync to inspect the active critical investigation.",
                what_to_highlight="Triggered error_rate rule and assigned operator.",
            ),
        ],
    ),
]

DEMO_SCENARIOS_BY_ID = {s.scenario_id: s for s in DEMO_SCENARIOS}
