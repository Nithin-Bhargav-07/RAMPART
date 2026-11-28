import React from 'react';
import {
  ShieldCheck,
  FlaskConical,
  Cpu,
  HelpCircle,
  Activity,
} from 'lucide-react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export type ProvenanceType = 'LIVE' | 'DEMO' | 'HISTORICAL_TEST' | 'UNVERIFIED';

export interface ProvenanceBadgeProps {
  provenance?: string | null;
  size?: 'sm' | 'md';
  className?: string;
  showIcon?: boolean;
}

const BADGE_CONFIG: Record<
  ProvenanceType,
  {
    label: string;
    description: string;
    className: string;
    icon: React.ComponentType<{ className?: string }>;
  }
> = {
  LIVE: {
    label: 'LIVE',
    description: 'Verified live Flagsmith configuration and genuine operational telemetry.',
    className:
      'bg-[#EBF6F1] text-[#245942] border-[#B6DEC9] dark:bg-[#152720] dark:text-[#59B99A] dark:border-[#204437]',
    icon: ShieldCheck,
  },
  DEMO: {
    label: 'DEMO',
    description: 'Synthetic fixture data. Guard and Gate evaluations are simulated demonstration values.',
    className:
      'bg-[#FDF9ED] text-[#7B5B28] border-[#E8DAB2] dark:bg-[#282216] dark:text-[#E6B45C] dark:border-[#463923]',
    icon: FlaskConical,
  },
  HISTORICAL_TEST: {
    label: 'HISTORICAL TEST',
    description: 'Automated test artifact created during test runs. Telemetry is simulated or absent.',
    className:
      'bg-[#EEF2F6] text-[#2C4A6F] border-[#C3D2E5] dark:bg-[#1A2533] dark:text-[#88A9CE] dark:border-[#2C3E55]',
    icon: Cpu,
  },
  UNVERIFIED: {
    label: 'UNVERIFIED',
    description: 'Insufficient snapshot or telemetry evidence to verify live operational authenticity.',
    className:
      'bg-[#F4F4F4] text-[#777777] border-[#E5E5E5] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241]',
    icon: HelpCircle,
  },
};

export const ProvenanceBadge: React.FC<ProvenanceBadgeProps> = ({
  provenance,
  size = 'sm',
  className,
  showIcon = true,
}) => {
  const normKey = (provenance || 'UNVERIFIED').toUpperCase() as ProvenanceType;
  const config = BADGE_CONFIG[normKey] || BADGE_CONFIG.UNVERIFIED;
  const Icon = config.icon;

  return (
    <span
      className={twMerge(
        clsx(
          'inline-flex items-center gap-1 font-mono font-semibold uppercase tracking-wider rounded-full border transition-colors',
          size === 'sm' ? 'px-2 py-0.5 text-3xs' : 'px-2.5 py-1 text-2xs',
          config.className,
          className
        )
      )}
      title={config.description}
    >
      {showIcon && <Icon className={size === 'sm' ? 'h-3 w-3 flex-shrink-0' : 'h-3.5 w-3.5 flex-shrink-0'} />}
      <span>{config.label}</span>
    </span>
  );
};

export interface EvidenceKindIndicatorProps {
  kind?: string | null;
  size?: 'sm' | 'md';
  className?: string;
}

export const EvidenceKindIndicator: React.FC<EvidenceKindIndicatorProps> = ({
  kind,
  size = 'sm',
  className,
}) => {
  const norm = (kind || 'MISSING').toUpperCase();
  let toneClass = 'bg-[#F4F4F4] text-[#777777] border-[#E5E5E5] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241]';
  let label = 'Evidence Missing';

  if (norm === 'LIVE') {
    toneClass = 'bg-[#EBF6F1] text-[#245942] border-[#B6DEC9] dark:bg-[#152720] dark:text-[#59B99A] dark:border-[#204437]';
    label = 'Live Telemetry';
  } else if (norm === 'SIMULATED') {
    toneClass = 'bg-[#FDF9ED] text-[#7B5B28] border-[#E8DAB2] dark:bg-[#282216] dark:text-[#E6B45C] dark:border-[#463923]';
    label = 'Simulated Evidence';
  } else if (norm === 'UNVERIFIED' || norm === 'INSUFFICIENT') {
    toneClass = 'bg-[#FCF7ED] text-[#7D5715] border-[#F2D79E] dark:bg-[#282216] dark:text-[#E6B45C] dark:border-[#463923]';
    label = 'Telemetry Unverified';
  }

  return (
    <span
      className={twMerge(
        clsx(
          'inline-flex items-center gap-1 font-mono rounded border',
          size === 'sm' ? 'px-1.5 py-0.5 text-3xs' : 'px-2 py-0.5 text-2xs',
          toneClass,
          className
        )
      )}
    >
      <Activity className={size === 'sm' ? 'h-2.5 w-2.5' : 'h-3 w-3'} />
      <span>{label}</span>
    </span>
  );
};
