import React, { useState } from 'react';
import { Modal, Button } from '../ui';
import type { AssigneeUser } from '../../types/domain';

interface ResolveModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (reason: string) => Promise<void>;
  findingTitle: string;
}

export const ResolveModal: React.FC<ResolveModalProps> = ({
  isOpen,
  onClose,
  onConfirm,
  findingTitle,
}) => {
  const [reason, setReason] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reason.trim()) {
      setError('Resolution reason is required.');
      return;
    }
    setError(null);
    setIsSubmitting(true);
    try {
      await onConfirm(reason.trim());
      setReason('');
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to resolve investigation.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Resolve Investigation Finding"
      description={`Mark finding "${findingTitle}" as resolved.`}
    >
      <form onSubmit={handleSubmit} className="space-y-4 pt-2">
        {error && (
          <div className="p-3 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60 rounded text-xs text-rose-700 dark:text-rose-300">
            {error}
          </div>
        )}
        <div>
          <label className="block text-xs font-semibold text-stone-700 dark:text-stone-300 mb-1">
            Resolution Summary / Root Cause <span className="text-rose-500">*</span>
          </label>
          <textarea
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            rows={3}
            placeholder="Describe what resolved the risk or why telemetry normalized..."
            className="w-full text-xs rounded-md border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] p-2.5 focus:outline-none focus:ring-2 focus:ring-[#477BC4] dark:focus:ring-[#83A9E8] focus:border-transparent font-sans"
            autoFocus
          />
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="outline" size="sm" type="button" onClick={onClose} disabled={isSubmitting}>
            Cancel
          </Button>
          <Button variant="primary" size="sm" type="submit" isLoading={isSubmitting}>
            Confirm Resolution
          </Button>
        </div>
      </form>
    </Modal>
  );
};

interface DismissModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (reason: string) => Promise<void>;
  findingTitle: string;
}

export const DismissModal: React.FC<DismissModalProps> = ({
  isOpen,
  onClose,
  onConfirm,
  findingTitle,
}) => {
  const [reason, setReason] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reason.trim()) {
      setError('Dismissal reason is required.');
      return;
    }
    setError(null);
    setIsSubmitting(true);
    try {
      await onConfirm(reason.trim());
      setReason('');
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to dismiss investigation.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Dismiss Investigation Finding"
      description={`Dismiss finding "${findingTitle}" as false-positive or intentional.`}
    >
      <form onSubmit={handleSubmit} className="space-y-4 pt-2">
        {error && (
          <div className="p-3 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60 rounded text-xs text-rose-700 dark:text-rose-300">
            {error}
          </div>
        )}
        <div>
          <label className="block text-xs font-semibold text-stone-700 dark:text-stone-300 mb-1">
            Reason for Dismissal <span className="text-rose-500">*</span>
          </label>
          <textarea
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            rows={3}
            placeholder="Explain why this finding is dismissed (e.g. expected load test, acknowledged maintenance window)..."
            className="w-full text-xs rounded-md border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] p-2.5 focus:outline-none focus:ring-2 focus:ring-[#477BC4] dark:focus:ring-[#83A9E8] focus:border-transparent font-sans"
            autoFocus
          />
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="outline" size="sm" type="button" onClick={onClose} disabled={isSubmitting}>
            Cancel
          </Button>
          <Button variant="destructive" size="sm" type="submit" isLoading={isSubmitting}>
            Confirm Dismissal
          </Button>
        </div>
      </form>
    </Modal>
  );
};

interface AssignModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (assigneeId: number | null) => Promise<void>;
  currentAssigneeId?: number | null;
  assignees: AssigneeUser[];
}

export const AssignModal: React.FC<AssignModalProps> = ({
  isOpen,
  onClose,
  onConfirm,
  currentAssigneeId,
  assignees,
}) => {
  const [selectedId, setSelectedId] = useState<number | null>(currentAssigneeId ?? null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      await onConfirm(selectedId);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update assignment.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Assign Investigation"
      description="Select an active operator or administrator to own this investigation."
    >
      <form onSubmit={handleSubmit} className="space-y-4 pt-2">
        {error && (
          <div className="p-3 bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60 rounded text-xs text-rose-700 dark:text-rose-300">
            {error}
          </div>
        )}
        <div>
          <label className="block text-xs font-semibold text-stone-700 dark:text-stone-300 mb-1">
            Assignee
          </label>
          <select
            value={selectedId === null ? '' : selectedId}
            onChange={(e) => setSelectedId(e.target.value === '' ? null : Number(e.target.value))}
            className="w-full text-xs rounded-md border border-[#E1E5EB] dark:border-[#303946] bg-white dark:bg-[#202630] text-[#202630] dark:text-[#F1F3F6] p-2 focus:outline-none focus:ring-2 focus:ring-[#477BC4] dark:focus:ring-[#83A9E8]"
          >
            <option value="">— Unassigned —</option>
            {assignees.map((user) => (
              <option key={user.id} value={user.id}>
                {user.username} ({user.role}) {user.full_name ? `- ${user.full_name}` : ''}
              </option>
            ))}
          </select>
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="outline" size="sm" type="button" onClick={onClose} disabled={isSubmitting}>
            Cancel
          </Button>
          <Button variant="primary" size="sm" type="submit" isLoading={isSubmitting}>
            Save Assignment
          </Button>
        </div>
      </form>
    </Modal>
  );
};
