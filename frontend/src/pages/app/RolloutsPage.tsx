import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  GitBranch,
  Plus,
  ArrowRight,
} from 'lucide-react';
import {
  PageHeader,
  Button,
  Card,
  CardContent,
  EmptyState,
  Modal,
  Input,
} from '../../components/ui';

export const RolloutsPage: React.FC = () => {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<'all' | 'canary' | 'stable' | 'blocked'>('all');
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Rollout Management"
        description="Progressive feature rollouts, canary percentage allocations, and active telemetry monitoring."
        breadcrumbs={[{ label: 'Console', href: '/app' }, { label: 'Rollouts' }]}
        actions={
          <Button
            variant="primary"
            size="sm"
            leftIcon={<Plus className="h-4 w-4" />}
            onClick={() => setIsCreateModalOpen(true)}
          >
            Create Rollout
          </Button>
        }
      />

      {/* Filter Tabs */}
      <div className="flex items-center justify-between border-b border-stone-200/80 dark:border-brand-slate-border pb-2">
        <div className="flex items-center gap-1">
          {[
            { id: 'all', label: 'All Rollouts' },
            { id: 'canary', label: 'Canary (Evaluating)' },
            { id: 'stable', label: 'Promoted (Stable)' },
            { id: 'blocked', label: 'Blocked / Rollback' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                activeTab === tab.id
                  ? 'bg-[#EAF1FA] text-[#477BC4] dark:bg-[#26364B] dark:text-[#83A9E8] font-semibold shadow-2xs'
                  : 'text-[#626C7A] dark:text-[#A0A8B5] hover:text-[#202630] dark:hover:text-[#F1F3F6] hover:bg-[#F4F5F7] dark:hover:bg-[#252D38]'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Rollouts List / Table view */}
      <Card>
        <CardContent className="p-0">
          <EmptyState
            icon={<GitBranch className="h-6 w-6 text-[#477BC4] dark:text-[#83A9E8]" />}
            title="No Rollouts Found"
            description="No rollouts match the selected criteria. Configure a Flagsmith connection in Settings, retrieve a configuration snapshot, and initiate a new rollout."
            action={
              <div className="flex gap-3">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => navigate('/app/settings')}
                >
                  Flagsmith Settings
                </Button>
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => setIsCreateModalOpen(true)}
                  leftIcon={<Plus className="h-4 w-4" />}
                >
                  Create Rollout
                </Button>
              </div>
            }
          />
        </CardContent>
      </Card>

      {/* Create Rollout Modal Scaffold */}
      <Modal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        title="Create Operational Rollout"
        description="Initialize a progressive rollout from a trusted configuration snapshot."
      >
        <div className="space-y-4 pt-2">
          <div className="p-3 rounded-lg bg-stone-50 dark:bg-slate-800/60 border border-stone-200 dark:border-slate-700 text-xs text-stone-600 dark:text-stone-400">
            <p className="font-semibold text-stone-800 dark:text-stone-200 mb-1">
              Prerequisite: Validated Snapshot
            </p>
            <p>
              Rollouts must be instantiated from a normalized Flagsmith configuration snapshot.
              The Gate engine will validate 6 deterministic safety checks before traffic is served.
            </p>
          </div>

          <Input
            label="Snapshot Identifier"
            placeholder="snap-0000-0000-0000"
            helperText="Identifier of a verified configuration snapshot from Chronicle"
          />

          <Input
            label="Feature Name"
            placeholder="e.g. checkout_new_payment_flow"
            helperText="Target feature name configured in Flagsmith"
          />

          <Input
            label="Initial Canary Traffic (%)"
            type="number"
            placeholder="5"
            helperText="Percentage of user traffic assigned to treatment variant (1–100)"
          />

          <div className="flex justify-end gap-2.5 pt-4 border-t border-stone-200 dark:border-slate-700">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setIsCreateModalOpen(false)}
            >
              Cancel
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                setIsCreateModalOpen(false);
                navigate('/app/gate');
              }}
              rightIcon={<ArrowRight className="h-4 w-4" />}
            >
              Proceed to Gate Validation
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
};
