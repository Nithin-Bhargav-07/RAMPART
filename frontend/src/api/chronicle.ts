import { apiClient } from './client';
import type {
  ChronicleEvent,
  ChronicleEventFilters,
  ChronicleIntegrityResult,
  ChronicleStreamSummary,
  ChronicleSummary,
} from '../types/safety';

export async function listChronicleEvents(
  filters: ChronicleEventFilters = {}
): Promise<ChronicleEvent[]> {
  return apiClient<ChronicleEvent[]>('/api/v1/chronicle/events', {
    params: {
      environment: filters.environment,
      feature_name: filters.feature_name,
      rollout_id: filters.rollout_id,
      incident_id: filters.incident_id,
      correlation_id: filters.correlation_id,
      event_type: filters.event_type,
      evidence_kind: filters.evidence_kind,
      start_time: filters.start_time,
      end_time: filters.end_time,
      limit: filters.limit,
      offset: filters.offset,
      ascending: filters.ascending,
    },
  });
}

export async function getChronicleEvent(eventId: string): Promise<ChronicleEvent> {
  return apiClient<ChronicleEvent>(
    `/api/v1/chronicle/events/${encodeURIComponent(eventId)}`
  );
}

export async function listChronicleStreams(): Promise<ChronicleStreamSummary[]> {
  return apiClient<ChronicleStreamSummary[]>('/api/v1/chronicle/streams');
}

export async function getChronicleSummary(): Promise<ChronicleSummary> {
  return apiClient<ChronicleSummary>('/api/v1/chronicle/summary');
}

export async function verifyChronicleIntegrity(
  options: { streamKey?: string; maxStreams?: number } = {}
): Promise<ChronicleIntegrityResult> {
  return apiClient<ChronicleIntegrityResult>('/api/v1/chronicle/integrity', {
    params: {
      stream_key: options.streamKey,
      max_streams: options.maxStreams,
    },
  });
}
