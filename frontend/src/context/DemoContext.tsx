import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import * as demoApi from '../api/demo';
import type { DemoScenario, DemoStatusResponse } from '../api/demo';
import { useAuth } from './AuthContext';

interface DemoContextValue {
  demoStatus: DemoStatusResponse | null;
  scenarios: DemoScenario[];
  isLoading: boolean;
  isSwitching: boolean;
  error: string | null;
  scenarioVersion: number;
  isManagerOpen: boolean;
  walkthroughOpen: boolean;
  walkthroughStepIndex: number;
  openManager: () => void;
  closeManager: () => void;
  refreshDemoState: () => Promise<void>;
  loadScenario: (scenarioId: string, startWalkthrough?: boolean) => Promise<DemoStatusResponse | null>;
  resetScenario: () => Promise<DemoStatusResponse | null>;
  exitDemo: () => Promise<DemoStatusResponse | null>;
  setWalkthroughOpen: (open: boolean) => void;
  setWalkthroughStepIndex: (idx: number) => void;
}

const DemoContext = createContext<DemoContextValue | undefined>(undefined);

export const DemoProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated } = useAuth();
  const [demoStatus, setDemoStatus] = useState<DemoStatusResponse | null>(null);
  const [scenarios, setScenarios] = useState<DemoScenario[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [isSwitching, setIsSwitching] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [scenarioVersion, setScenarioVersion] = useState<number>(0);
  const [isManagerOpen, setIsManagerOpen] = useState<boolean>(false);
  const [walkthroughOpen, setWalkthroughOpen] = useState<boolean>(false);
  const [walkthroughStepIndex, setWalkthroughStepIndex] = useState<number>(0);

  const refreshDemoState = useCallback(async () => {
    if (!isAuthenticated) {
      setDemoStatus(null);
      return;
    }
    setIsLoading(true);
    setError(null);
    try {
      const [statusRes, catalogRes] = await Promise.all([
        demoApi.getDemoStatus(),
        demoApi.listDemoScenarios(),
      ]);
      setDemoStatus(statusRes);
      setScenarios(catalogRes.scenarios || []);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load Demo Mode status');
    } finally {
      setIsLoading(false);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    refreshDemoState();
  }, [refreshDemoState]);

  const loadScenario = useCallback(
    async (scenarioId: string, startWalkthrough = false): Promise<DemoStatusResponse | null> => {
      setIsSwitching(true);
      setError(null);
      try {
        const res = await demoApi.loadDemoScenario(scenarioId);
        setDemoStatus(res);
        setScenarioVersion((v) => v + 1);
        setWalkthroughStepIndex(0);
        setWalkthroughOpen(startWalkthrough);
        setIsManagerOpen(false);
        return res;
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : 'Failed to load demo scenario');
        return null;
      } finally {
        setIsSwitching(false);
      }
    },
    []
  );

  const resetScenario = useCallback(async (): Promise<DemoStatusResponse | null> => {
    setIsSwitching(true);
    setError(null);
    try {
      const res = await demoApi.resetDemoScenario();
      setDemoStatus(res);
      setScenarioVersion((v) => v + 1);
      setWalkthroughStepIndex(0);
      return res;
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to reset demo scenario');
      return null;
    } finally {
      setIsSwitching(false);
    }
  }, []);

  const exitDemo = useCallback(async (): Promise<DemoStatusResponse | null> => {
    setIsSwitching(true);
    setError(null);
    try {
      const res = await demoApi.exitDemoMode();
      setDemoStatus(res);
      setScenarioVersion((v) => v + 1);
      setWalkthroughOpen(false);
      setWalkthroughStepIndex(0);
      setIsManagerOpen(false);
      return res;
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to exit Demo Mode');
      return null;
    } finally {
      setIsSwitching(false);
    }
  }, []);

  return (
    <DemoContext.Provider
      value={{
        demoStatus,
        scenarios,
        isLoading,
        isSwitching,
        error,
        scenarioVersion,
        isManagerOpen,
        walkthroughOpen,
        walkthroughStepIndex,
        openManager: () => setIsManagerOpen(true),
        closeManager: () => setIsManagerOpen(false),
        refreshDemoState,
        loadScenario,
        resetScenario,
        exitDemo,
        setWalkthroughOpen,
        setWalkthroughStepIndex,
      }}
    >
      {children}
    </DemoContext.Provider>
  );
};

export function useDemo(): DemoContextValue {
  const ctx = useContext(DemoContext);
  if (!ctx) {
    throw new Error('useDemo must be used within a DemoProvider');
  }
  return ctx;
}
