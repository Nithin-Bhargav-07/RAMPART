import React from 'react';
import { Hash, Info } from 'lucide-react';
import { Badge } from '../ui';
import { EvidenceKindBadge } from './EvidenceBadge';
import {
  describeChronicleEvent,
  formatTimestamp,
  humanizeEventType,
} from '../../utils/safetyUtils';
import type { ChronicleEvent } from '../../types/safety';

export interface ChronicleEventDetailProps {
  event: ChronicleEvent;
  className?: string;
}

const MetaRow: React.FC<{ label: string; value: React.ReactNode }> = ({
  label,
  value,
}) => (
  <div className="min-w-0">
    <span className="text-3xs uppercase tracking-wider font-mono text-[#999999] dark:text-[#777F90] block">
      {label}
    </span>
    <span className="text-2xs text-[#1F1F1F] dark:text-[#ECECF4] font-mono break-all">
      {value || '—'}
    </span>
  </div>
);

export const ChronicleEventDetail: React.FC<ChronicleEventDetailProps> = ({
  event,
  className,
}) => {
  return (
    <div className={`space-y-3 ${className || ''}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4]">
              {humanizeEventType(event.event_type)}
            </span>
            <EvidenceKindBadge kind={event.evidence_kind} />
            <Badge variant="outline" size="sm" className="font-mono text-3xs">
              {event.source_component}
            </Badge>
          </div>
          <p className="text-2xs text-[#777777] dark:text-[#A1A5B5] mt-1">
            {describeChronicleEvent(event)}
          </p>
        </div>
        <span className="text-3xs font-mono text-[#999999] dark:text-[#777F90]">
          {formatTimestamp(event.event_timestamp)}
        </span>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 p-3 rounded-lg bg-[#F4F4F4] dark:bg-[#12151D]/50 border border-[#E5E5E5] dark:border-[#2B3241]">
        <MetaRow label="Stream" value={event.stream_key} />
        <MetaRow label="Sequence" value={event.stream_sequence} />
        <MetaRow label="Environment" value={event.environment} />
        <MetaRow label="Feature" value={event.feature_name} />
        <MetaRow label="Experiment" value={event.experiment_id} />
        <MetaRow label="Rollout" value={event.rollout_id} />
        <MetaRow label="Incident" value={event.incident_id} />
        <MetaRow label="Correlation" value={event.correlation_id} />
        <MetaRow label="Recorded" value={formatTimestamp(event.recorded_timestamp)} />
        <MetaRow label="Schema" value={event.schema_version} />
        <MetaRow label="Event ID" value={event.event_id} />
        <MetaRow label="Payload hash" value={event.payload_hash} />
      </div>

      <div>
        <span className="text-3xs uppercase tracking-wider font-mono text-[#999999] dark:text-[#777F90] block mb-1">
          Payload
        </span>
        <pre className="max-h-64 overflow-auto rounded-lg bg-stone-900 text-stone-200 border border-stone-800 p-3 text-3xs font-mono leading-relaxed">
          {JSON.stringify(event.payload, null, 2)}
        </pre>
      </div>

      <div className="p-3 rounded-lg bg-[#F4F4F4] dark:bg-[#12151D]/50 border border-[#E5E5E5] dark:border-[#2B3241] space-y-1.5">
        <span className="text-2xs font-semibold text-[#1F1F1F] dark:text-[#ECECF4] flex items-center gap-1.5">
          <Hash className="h-3.5 w-3.5 text-[#1F1F1F] dark:text-[#ECECF4]" />
          Hash chain linkage
        </span>
        <div className="space-y-1 text-3xs font-mono break-all text-[#777777] dark:text-[#A1A5B5]">
          <p>
            <span className="text-[#999999] dark:text-[#777F90]">previous:</span>{' '}
            {event.previous_event_hash || 'genesis'}
          </p>
          <p>
            <span className="text-[#999999] dark:text-[#777F90]">event_hash:</span>{' '}
            {event.event_hash}
          </p>
        </div>
        <p className="text-3xs text-[#999999] dark:text-[#777F90] flex items-start gap-1.5">
          <Info className="h-3 w-3 mt-0.5 shrink-0" />
          Displaying recorded hashes does not verify them. Run stream integrity
          verification to check the chain.
        </p>
      </div>
    </div>
  );
};
