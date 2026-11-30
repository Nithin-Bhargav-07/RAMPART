import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Filter,
  Hash,
  RefreshCw,
  ScrollText,
  ShieldCheck,
  XCircle,
} from 'lucide-react';
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  ErrorBanner,
  Input,
  LoadingState,
  PageHeader,
  Select,
} from '../../components/ui';
import { ChronicleEventDetail, EvidenceKindBadge } from '../../components/safety';
import { useAuth } from '../../context/AuthContext';
import * as chronicleApi from '../../api/chronicle';
import type {
  ChronicleEvent,
  ChronicleIntegrityResult,
  ChronicleStreamSummary,
  ChronicleSummary,
} from '../../types/safety';
import {
  canReadChronicle,
  classifyApiError,
  formatCount,
  formatTimestamp,
  humanizeEventType,
  summarizeIntegrity,
  type ClassifiedApiError,
} from '../../utils/safetyUtils';

interface AppliedFilters {
  environment: string;
  feature_name: string;
  rollout_id: string;
  evidence_kind: string;
  limit: number;
}

const INITIAL_FILTERS: AppliedFilters = {
  environment: '',
  feature_name: '',
  rollout_id: '',
  evidence_kind: '',
  limit: 50,
};

const INTEGRITY_TONE_CLASSES: Record<string, string> = {
  healthy:
    'bg-[#EBF6F1] text-[#245942] border-[#B6DEC9] dark:bg-[#1B2B23] dark:text-[#7BCBB0] dark:border-[#2D4A3B]',
  warning:
    'bg-[#FCF7ED] text-[#7D5715] border-[#F2D79E] dark:bg-[#2C2417] dark:text-[#E6C078] dark:border-[#4D3E25]',
  critical:
    'bg-[#FDF1F2] text-[#8B2127] border-[#F4B6BA] dark:bg-[#2D1B1E] dark:text-[#F09B9F] dark:border-[#4F2B30]',
  info:
    'bg-[#F6F7ED] text-[#1F1F1F] border-[#E5E5E5] dark:bg-[#202635] dark:text-[#ECECF4] dark:border-[#2B3241]',
  neutral:
    'bg-[#F4F5F7] text-[#626C7A] border-[#E1E5EB] dark:bg-[#202635] dark:text-[#A1A5B5] dark:border-[#2B3241]',
};

function errorTitle(kind: ClassifiedApiError['kind']): string {
  switch (kind) {
    case 'forbidden':
      return 'Chronicle access denied';
    case 'unauthorized':
      return 'Session expired';
    case 'unavailable':
      return 'Chronicle storage unavailable';
    case 'network':
      return 'Backend unreachable';
    default:
      return 'Chronicle request failed';
  }
}

export const ChroniclePage: React.FC = () => {
  const { user } = useAuth();
  const allowed = canReadChronicle(user?.role);

  const [summary, setSummary] = useState<ChronicleSummary | null>(null);
  const [summaryLoading, setSummaryLoading] = useState(true);
  const [summaryError, setSummaryError] = useState<ClassifiedApiError | null>(null);

  const [streams, setStreams] = useState<ChronicleStreamSummary[]>([]);
  const [streamsLoading, setStreamsLoading] = useState(true);
  const [streamsError, setStreamsError] = useState<ClassifiedApiError | null>(null);

  const [events, setEvents] = useState<ChronicleEvent[]>([]);
  const [eventsLoading, setEventsLoading] = useState(true);
  const [eventsError, setEventsError] = useState<ClassifiedApiError | null>(null);

  const [draftFilters, setDraftFilters] = useState<AppliedFilters>(INITIAL_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState<AppliedFilters>(INITIAL_FILTERS);
  const [expandedEventId, setExpandedEventId] = useState<string | null>(null);

  const [integrity, setIntegrity] = useState<ChronicleIntegrityResult | null>(null);
  const [integrityLoading, setIntegrityLoading] = useState(false);
  const [integrityError, setIntegrityError] = useState<ClassifiedApiError | null>(null);
  const [verifyingStream, setVerifyingStream] = useState<string | null>(null);

  const loadOverview = useCallback(async () => {
    if (!allowed) return;
    setSummaryLoading(true);
    setStreamsLoading(true);
    setSummaryError(null);
    setStreamsError(null);

    const [summaryResult, streamsResult] = await Promise.allSettled([
      chronicleApi.getChronicleSummary(),
      chronicleApi.listChronicleStreams(),
    ]);

    if (summaryResult.status === 'fulfilled') {
      setSummary(summaryResult.value);
    } else {
      setSummary(null);
      setSummaryError(classifyApiError(summaryResult.reason));
    }
    setSummaryLoading(false);

    if (streamsResult.status === 'fulfilled') {
      setStreams(streamsResult.value);
    } else {
      setStreams([]);
      setStreamsError(classifyApiError(streamsResult.reason));
    }
    setStreamsLoading(false);
  }, [allowed]);

  const loadEvents = useCallback(async () => {
    if (!allowed) return;
    setEventsLoading(true);
    setEventsError(null);
    try {
      const data = await chronicleApi.listChronicleEvents({
        environment: appliedFilters.environment || undefined,
        feature_name: appliedFilters.feature_name || undefined,
        rollout_id: appliedFilters.rollout_id || undefined,
        evidence_kind: appliedFilters.evidence_kind
          ? [appliedFilters.evidence_kind]
          : undefined,
        limit: appliedFilters.limit,
      });
      setEvents(data);
      setExpandedEventId(null);
    } catch (err) {
      setEvents([]);
      setEventsError(classifyApiError(err));
    } finally {
      setEventsLoading(false);
    }
  }, [allowed, appliedFilters]);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  useEffect(() => {
    loadEvents();
  }, [loadEvents]);

  const handleApplyFilters = () => {
    setAppliedFilters({ ...draftFilters });
  };

  const handleResetFilters = () => {
    setDraftFilters(INITIAL_FILTERS);
    setAppliedFilters(INITIAL_FILTERS);
  };

  const verifyStream = async (streamKey: string) => {
    setVerifyingStream(streamKey);
    setIntegrityLoading(true);
    setIntegrityError(null);
    try {
      setIntegrity(await chronicleApi.verifyChronicleIntegrity({ streamKey }));
    } catch (err) {
      setIntegrity(null);
      setIntegrityError(classifyApiError(err));
    } finally {
      setIntegrityLoading(false);
      setVerifyingStream(null);
    }
  };

  const verifyAllStreams = async () => {
    setIntegrityLoading(true);
    setIntegrityError(null);
    try {
      setIntegrity(await chronicleApi.verifyChronicleIntegrity({ maxStreams: 50 }));
    } catch (err) {
      setIntegrity(null);
      setIntegrityError(classifyApiError(err));
    } finally {
      setIntegrityLoading(false);
    }
  };

  const integritySummary = useMemo(() => summarizeIntegrity(integrity), [integrity]);
  const evidenceKindCounts = useMemo(
    () => Object.entries(summary?.evidence_kind_counts || {}),
    [summary]
  );

  if (!allowed) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Chronicle Audit Journal"
          description="Read-only, append-only operational evidence journal."
          breadcrumbs={[{ label: 'Console', href: '/app' }, { label: 'Chronicle' }]}
        />
        <EmptyState
          icon={<ScrollText className="h-6 w-6 text-[#1F1F1F] dark:text-[#ECECF4]" />}
          title="Chronicle access denied"
          description="Chronicle requires an authenticated ADMIN, OPERATOR, DEVELOPER, or DEMO role. The backend enforces this restriction."
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Chronicle Audit Journal"
        description="Read-only, append-only operational evidence. Every snapshot, Gate assessment, Guard assessment and operator decision is recorded with a SHA-256 hash chain."
        breadcrumbs={[{ label: 'Console', href: '/app' }, { label: 'Chronicle' }]}
        badge={<Badge variant="accent">READ-ONLY</Badge>}
        actions={
          <Button
            variant="outline"
            size="sm"
            leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
            onClick={() => {
              loadOverview();
              loadEvents();
            }}
            isLoading={summaryLoading || streamsLoading || eventsLoading}
          >
            Refresh
          </Button>
        }
      />

      {/* Aggregate counts from the backend summary endpoint */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardContent className="p-4">
            <span className="text-3xs uppercase tracking-wider font-mono text-[#8992A0] dark:text-[#777F90] block">
              Total events
            </span>
            <span className="text-2xl font-bold font-mono text-[#202630] dark:text-[#ECECF4]">
              {summaryLoading ? '—' : formatCount(summary?.total_events)}
            </span>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <span className="text-3xs uppercase tracking-wider font-mono text-[#8992A0] dark:text-[#777F90] block">
              Streams
            </span>
            <span className="text-2xl font-bold font-mono text-[#202630] dark:text-[#ECECF4]">
              {summaryLoading ? '—' : formatCount(summary?.stream_count)}
            </span>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <span className="text-3xs uppercase tracking-wider font-mono text-[#8992A0] dark:text-[#777F90] block">
              First event
            </span>
            <span className="text-2xs font-mono text-[#202630] dark:text-[#ECECF4]">
              {summaryLoading ? '—' : formatTimestamp(summary?.first_event_timestamp)}
            </span>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <span className="text-3xs uppercase tracking-wider font-mono text-[#8992A0] dark:text-[#777F90] block">
              Last event
            </span>
            <span className="text-2xs font-mono text-[#202630] dark:text-[#ECECF4]">
              {summaryLoading ? '—' : formatTimestamp(summary?.last_event_timestamp)}
            </span>
          </CardContent>
        </Card>
      </div>

      {summaryError && (
        <ErrorBanner
          title={errorTitle(summaryError.kind)}
          message={summaryError.message}
        />
      )}

      {/* Integrity verification */}
      <Card>
        <CardHeader>
          <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
            <div>
              <CardTitle className="text-base flex items-center gap-2">
                <Hash className="h-4 w-4 text-[#1F1F1F] dark:text-[#ECECF4]" />
                Hash-chain integrity verification
              </CardTitle>
              <CardDescription>
                Verification confirms internal sequential SHA-256 consistency and detects payload
                tampering across recorded events. It does not provide external timestamp anchoring
                or protection against unanchored tail truncation.
              </CardDescription>
            </div>
            <Button
              variant="primary"
              size="sm"
              leftIcon={<ShieldCheck className="h-3.5 w-3.5" />}
              onClick={verifyAllStreams}
              isLoading={integrityLoading && !verifyingStream}
              disabled={streams.length === 0 || integrityLoading}
            >
              Verify all streams
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          <div
            className={`rounded-lg border p-3 ${INTEGRITY_TONE_CLASSES[integritySummary.tone]}`}
          >
            <div className="flex items-start gap-2">
              {integritySummary.tone === 'healthy' ? (
                <CheckCircle2 className="h-4 w-4 mt-0.5 shrink-0" />
              ) : integritySummary.tone === 'critical' ? (
                <XCircle className="h-4 w-4 mt-0.5 shrink-0" />
              ) : (
                <Hash className="h-4 w-4 mt-0.5 shrink-0" />
              )}
              <div>
                <p className="text-xs font-semibold">{integritySummary.headline}</p>
                <p className="text-2xs mt-0.5">{integritySummary.detail}</p>
                {integrity && (
                  <p className="text-3xs font-mono mt-1">
                    Checked at {formatTimestamp(integrity.checked_at)} ·{' '}
                    {integritySummary.checkedStreams} checked ·{' '}
                    {integritySummary.skippedStreams} skipped ·{' '}
                    {integritySummary.eventCount} events
                  </p>
                )}
              </div>
            </div>
          </div>

          {integrityError && (
            <ErrorBanner
              title={errorTitle(integrityError.kind)}
              message={integrityError.message}
            />
          )}

          {integrity && integrity.streams_checked.length > 0 && (
            <div className="overflow-x-auto rounded-lg border border-[#E1E5EB] dark:border-[#2B3241]">
              <table className="w-full text-left text-2xs font-mono">
                <thead className="bg-[#F9FAFB] dark:bg-[#202635] border-b border-[#E1E5EB] dark:border-[#2B3241] text-[#626C7A] dark:text-[#A1A5B5] text-3xs uppercase tracking-wider">
                  <tr>
                    <th className="px-3 py-2">Stream</th>
                    <th className="px-3 py-2">Result</th>
                    <th className="px-3 py-2">Events</th>
                    <th className="px-3 py-2">Errors</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E1E5EB] dark:divide-[#2B3241] bg-white dark:bg-[#191E29]">
                  {integrity.streams_checked.map((stream) => (
                    <tr key={stream.stream_key}>
                      <td className="px-3 py-2 break-all">{stream.stream_key}</td>
                      <td className="px-3 py-2">
                        {stream.is_valid ? (
                          <span className="inline-flex items-center gap-1 text-[#245942] dark:text-[#7BCBB0]">
                            <CheckCircle2 className="h-3 w-3" /> VALID
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-[#8B2127] dark:text-[#F09B9F]">
                            <XCircle className="h-3 w-3" /> INVALID
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-2">{stream.event_count}</td>
                      <td className="px-3 py-2 text-[#8B2127] dark:text-[#F09B9F]">
                        {stream.errors.length > 0 ? stream.errors.join('; ') : '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {integrity && integrity.streams_skipped.length > 0 && (
            <div className="rounded-lg border border-[#F2D79E] dark:border-[#4D3E25] bg-[#FCF7ED] dark:bg-[#2C2417] p-3">
              <p className="text-2xs font-semibold text-[#7D5715] dark:text-[#E6C078]">
                Not checked ({integrity.streams_skipped.length})
              </p>
              <p className="text-3xs font-mono text-[#7D5715] dark:text-[#E6C078] mt-1 break-all">
                {integrity.streams_skipped.join(', ')}
              </p>
            </div>
          )}

          {integrity && integrity.errors.length > 0 && (
            <div className="rounded-lg border border-[#F4B6BA] dark:border-[#4F2B30] bg-[#FDF1F2] dark:bg-[#2D1B1E] p-3">
              <p className="text-2xs font-semibold text-[#8B2127] dark:text-[#F09B9F]">
                Verification errors ({integrity.errors.length})
              </p>
              <ul className="mt-1 space-y-1 text-3xs font-mono text-[#8B2127] dark:text-[#F09B9F]">
                {integrity.errors.map((error, index) => (
                  <li key={`${error}-${index}`}>{error}</li>
                ))}
              </ul>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Streams */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Streams</CardTitle>
          <CardDescription>
            Each stream is an independent append-only hash chain. Verify a stream to check
            its complete recorded chain.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {streamsLoading ? (
            <LoadingState message="Loading Chronicle streams..." />
          ) : streamsError ? (
            <ErrorBanner
              title={errorTitle(streamsError.kind)}
              message={streamsError.message}
            />
          ) : streams.length === 0 ? (
            <EmptyState
              icon={<ScrollText className="h-6 w-6 text-[#1F1F1F] dark:text-[#ECECF4]" />}
              title="No Chronicle streams yet"
              description="Streams are created automatically when the first evidence event is recorded."
            />
          ) : (
            <div className="overflow-x-auto rounded-lg border border-[#E1E5EB] dark:border-[#2B3241]">
              <table className="w-full text-left text-2xs font-mono">
                <thead className="bg-[#F9FAFB] dark:bg-[#202635] border-b border-[#E1E5EB] dark:border-[#2B3241] text-[#626C7A] dark:text-[#A1A5B5] text-3xs uppercase tracking-wider">
                  <tr>
                    <th className="px-3 py-2">Stream key</th>
                    <th className="px-3 py-2">Events</th>
                    <th className="px-3 py-2">Head seq.</th>
                    <th className="px-3 py-2">Last event</th>
                    <th className="px-3 py-2 text-right">Integrity</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E1E5EB] dark:divide-[#2B3241] bg-white dark:bg-[#191E29]">
                  {streams.map((stream) => (
                    <tr key={stream.stream_key}>
                      <td className="px-3 py-2 break-all">{stream.stream_key}</td>
                      <td className="px-3 py-2">{stream.event_count}</td>
                      <td className="px-3 py-2">{stream.head_sequence}</td>
                      <td className="px-3 py-2">
                        {formatTimestamp(stream.last_event_timestamp)}
                      </td>
                      <td className="px-3 py-2 text-right">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => verifyStream(stream.stream_key)}
                          isLoading={verifyingStream === stream.stream_key}
                          disabled={integrityLoading}
                          className="text-3xs h-7"
                        >
                          Verify
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Filters */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Filter className="h-4 w-4 text-[#1F1F1F] dark:text-[#ECECF4]" />
            Event filters
          </CardTitle>
          <CardDescription>
            Filters are applied by the backend. Invalid filter values are rejected rather
            than silently ignored.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <Input
              label="Environment"
              value={draftFilters.environment}
              onChange={(event) =>
                setDraftFilters((prev) => ({
                  ...prev,
                  environment: event.target.value,
                }))
              }
              placeholder="production"
            />
            <Input
              label="Feature name"
              value={draftFilters.feature_name}
              onChange={(event) =>
                setDraftFilters((prev) => ({
                  ...prev,
                  feature_name: event.target.value,
                }))
              }
              placeholder="checkout"
            />
            <Input
              label="Rollout ID"
              value={draftFilters.rollout_id}
              onChange={(event) =>
                setDraftFilters((prev) => ({
                  ...prev,
                  rollout_id: event.target.value,
                }))
              }
              placeholder="ro-..."
            />
            <Select
              label="Evidence kind"
              value={draftFilters.evidence_kind}
              onChange={(event) =>
                setDraftFilters((prev) => ({
                  ...prev,
                  evidence_kind: event.target.value,
                }))
              }
            >
              <option value="">All evidence kinds</option>
              <option value="PRODUCTION">PRODUCTION</option>
              <option value="SIMULATED">SIMULATED</option>
              <option value="OPERATOR_RECORDED">OPERATOR_RECORDED</option>
              <option value="SYSTEM_GENERATED">SYSTEM_GENERATED</option>
            </Select>
          </div>
          <div className="flex flex-wrap items-end justify-between gap-2">
            <div className="w-full sm:w-40">
              <Select
                label="Limit"
                value={String(draftFilters.limit)}
                onChange={(event) =>
                  setDraftFilters((prev) => ({
                    ...prev,
                    limit: Number(event.target.value),
                  }))
                }
              >
                {[25, 50, 100, 200].map((limit) => (
                  <option key={limit} value={limit}>
                    {limit} events
                  </option>
                ))}
              </Select>
            </div>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={handleResetFilters}>
                Reset
              </Button>
              <Button variant="primary" size="sm" onClick={handleApplyFilters}>
                Apply filters
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Evidence kind counts */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Recorded evidence kinds</CardTitle>
          <CardDescription>
            Counts reported by the Chronicle summary endpoint for all recorded events.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {summaryLoading ? (
            <LoadingState message="Loading evidence counts..." />
          ) : evidenceKindCounts.length === 0 ? (
            <p className="text-xs text-[#8992A0] dark:text-[#777F90] italic">
              No evidence kinds have been recorded yet.
            </p>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              {evidenceKindCounts.map(([kind, count]) => (
                <div
                  key={kind}
                  className="p-3 rounded-lg bg-white dark:bg-[#191E29] border border-[#E1E5EB] dark:border-[#2B3241]"
                >
                  <EvidenceKindBadge kind={kind} />
                  <p className="text-lg font-bold font-mono text-[#202630] dark:text-[#ECECF4] mt-2">
                    {formatCount(count)}
                  </p>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Event timeline */}
      <Card>
        <CardHeader>
          <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2">
            <div>
              <CardTitle className="text-base">Event timeline</CardTitle>
              <CardDescription>
                Newest first. Showing {events.length} event{events.length === 1 ? '' : 's'}{' '}
                for the applied filters.
              </CardDescription>
            </div>
            <Badge variant="outline" size="sm" className="font-mono text-3xs">
              LIMIT {appliedFilters.limit}
            </Badge>
          </div>
        </CardHeader>
        <CardContent>
          {eventsLoading ? (
            <LoadingState message="Loading Chronicle events..." />
          ) : eventsError ? (
            <ErrorBanner
              title={errorTitle(eventsError.kind)}
              message={eventsError.message}
            />
          ) : events.length === 0 ? (
            <EmptyState
              icon={<ScrollText className="h-6 w-6 text-[#1F1F1F] dark:text-[#ECECF4]" />}
              title="No events match these filters"
              description="Chronicle records evidence automatically when snapshots are retrieved, Gate or Guard assessments run, or operators change rollout lifecycle state."
            />
          ) : (
            <div className="space-y-2">
              {events.map((event) => {
                const expanded = expandedEventId === event.event_id;
                return (
                  <div
                    key={event.event_id}
                    className="rounded-lg border border-[#E1E5EB] dark:border-[#2B3241] bg-white dark:bg-[#191E29]"
                  >
                    <button
                      type="button"
                      onClick={() =>
                        setExpandedEventId(expanded ? null : event.event_id)
                      }
                      className="w-full text-left p-3 flex items-start gap-3 hover:bg-[#F9FAFB] dark:hover:bg-[#202635]/50 transition-colors"
                      aria-expanded={expanded}
                    >
                      <span className="mt-0.5 text-[#8992A0] dark:text-[#777F90]">
                        {expanded ? (
                          <ChevronDown className="h-4 w-4" />
                        ) : (
                          <ChevronRight className="h-4 w-4" />
                        )}
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="flex flex-wrap items-center gap-2">
                          <span className="text-xs font-semibold text-[#202630] dark:text-[#ECECF4]">
                            {humanizeEventType(event.event_type)}
                          </span>
                          <EvidenceKindBadge kind={event.evidence_kind} />
                          <Badge
                            variant="outline"
                            size="sm"
                            className="font-mono text-3xs"
                          >
                            {event.source_component}
                          </Badge>
                        </span>
                        <span className="block text-2xs text-[#626C7A] dark:text-[#A1A5B5] mt-1">
                          {event.feature_name} · {event.environment} ·{' '}
                          {event.rollout_id || 'no rollout'} · seq{' '}
                          {event.stream_sequence}
                        </span>
                        <span className="block text-3xs font-mono text-[#8992A0] dark:text-[#777F90] mt-1 truncate">
                          {event.event_id} · {formatTimestamp(event.event_timestamp)}
                        </span>
                      </span>
                    </button>
                    {expanded && (
                      <div className="border-t border-[#E1E5EB] dark:border-[#2B3241] p-3">
                        <ChronicleEventDetail event={event} />
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};
