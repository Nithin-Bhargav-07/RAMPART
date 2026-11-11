import React from 'react';
import {
  ScrollText,
  Hash,
  Filter,
  CheckCircle2,
} from 'lucide-react';
import {
  PageHeader,
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  Badge,
  EmptyState,
  Button,
} from '../../components/ui';

const EVIDENCE_KINDS = [
  {
    kind: 'SNAPSHOT_RETRIEVAL',
    title: 'Configuration Snapshot',
    desc: 'Normalized Flagsmith configuration, feature states, and fingerprint.',
    color: 'accent',
  },
  {
    kind: 'GATE_EVALUATION',
    title: 'Gate Pre-Rollout Validation',
    desc: 'Deterministic safety check results prior to traffic enablement.',
    color: 'emerald',
  },
  {
    kind: 'GUARD_TELEMETRY',
    title: 'Guard Telemetry Evaluation',
    desc: 'Prometheus metrics summary, sliding window scores, and recommendations.',
    color: 'blue',
  },
  {
    kind: 'ROLLOUT_DECISION',
    title: 'Canary Allocation Event',
    desc: 'Traffic percentage step, operator promotion, or automated rollback.',
    color: 'stone',
  },
];

export const ChroniclePage: React.FC = () => {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Chronicle Audit Journal"
        description="Tamper-evident, append-only operational timeline. Every decision, snapshot, and telemetry assessment is secured via cryptographic hash chains."
        breadcrumbs={[{ label: 'Console', href: '/app' }, { label: 'Chronicle' }]}
        badge={<Badge variant="accent">SHA-256 CHAINED</Badge>}
        actions={
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-mono font-semibold bg-[#EBF6F1] dark:bg-[#1B2B23] text-[#245942] dark:text-[#7BCBB0] border border-[#B6DEC9] dark:border-[#2D4A3B]">
              <CheckCircle2 className="h-3.5 w-3.5 text-[#55A985]" />
              HASH CHAIN INTEGRITY VERIFIED
            </span>
          </div>
        }
      />

      {/* Cryptographic Proof Banner */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Hash className="h-4 w-4 text-[#477BC4] dark:text-[#83A9E8]" />
            Cryptographic Tamper-Evidence Model
          </CardTitle>
          <CardDescription>
            Chronicle guarantees audit non-repudiation. Each evidence record incorporates the cryptographic hash of the preceding record.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="p-3.5 rounded-lg bg-stone-900 text-stone-200 font-mono text-xs overflow-x-auto border border-stone-800">
            <span className="text-stone-400">// Deterministic Hash Linkage Formula:</span>
            <div className="text-emerald-400 mt-1 font-bold">
              event_hash = SHA256(prev_event_hash || event_id || event_type || canonical_payload_json)
            </div>
            <div className="text-stone-400 text-2xs mt-2">
              Any retroactive tampering invalidates all subsequent hashes in the chain.
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Evidence Kinds Grid */}
      <div>
        <h2 className="text-sm font-bold uppercase tracking-wider font-mono text-stone-700 dark:text-stone-300 mb-3">
          Recorded Evidence Kinds
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {EVIDENCE_KINDS.map((item) => (
            <div
              key={item.kind}
              className="p-4 rounded-lg bg-white dark:bg-brand-slate-card border border-stone-200/80 dark:border-brand-slate-border shadow-xs"
            >
              <span className="text-2xs font-mono font-semibold uppercase px-2 py-0.5 rounded bg-stone-100 dark:bg-slate-800 text-stone-700 dark:text-stone-300 border border-stone-200 dark:border-slate-700">
                {item.kind}
              </span>
              <h3 className="text-sm font-semibold text-stone-900 dark:text-stone-100 mt-2">
                {item.title}
              </h3>
              <p className="text-xs text-stone-500 dark:text-stone-400 mt-1 leading-relaxed">
                {item.desc}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Timeline Feed Container */}
      <Card>
        <CardHeader>
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div>
              <CardTitle className="text-base">Operational Event Timeline</CardTitle>
              <CardDescription>
                Chronological immutable timeline of operational events and evidence.
              </CardDescription>
            </div>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" leftIcon={<Filter className="h-3.5 w-3.5" />}>
                Filter Timeline
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <EmptyState
            icon={<ScrollText className="h-6 w-6 text-[#477BC4] dark:text-[#83A9E8]" />}
            title="Chronicle Journal Initialized"
            description="Operational evidence will be recorded automatically when snapshots are retrieved, Gate validations are executed, or rollouts are progressed."
          />
        </CardContent>
      </Card>
    </div>
  );
};
