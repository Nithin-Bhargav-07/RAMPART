import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import type { AdminUser, AdminLoginRequest, AdminSetupRequest } from '../types/auth';
import * as authApi from '../api/auth';
import { ApiClientError } from '../api/client';

interface AuthContextType {
  user: AdminUser | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  setupRequired: boolean | null;
  csrfToken: string | null;
  login: (credentials: AdminLoginRequest) => Promise<void>;
  setup: (credentials: AdminSetupRequest) => Promise<void>;
  logout: () => Promise<void>;
  refreshAuth: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AdminUser | null>(null);
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [setupRequired, setSetupRequired] = useState<boolean | null>(null);
  const [csrfToken, setCsrfTokenState] = useState<string | null>(null);

  const initAuth = useCallback(async () => {
    setIsLoading(true);
    try {
      // 1. Check if one-time admin setup is required
      const setupStatus = await authApi.getSetupStatus();
      setSetupRequired(setupStatus.setup_required);

      if (setupStatus.setup_required) {
        setUser(null);
        setIsAuthenticated(false);
        setCsrfTokenState(null);
        setIsLoading(false);
        return;
      }

      // 2. Setup is complete, verify if there is an active session cookie
      try {
        const authStatus = await authApi.getCurrentUser();
        if (authStatus.authenticated && authStatus.user) {
          setUser(authStatus.user);
          setIsAuthenticated(true);
          setCsrfTokenState(authStatus.csrf_token);
        } else {
          setUser(null);
          setIsAuthenticated(false);
          setCsrfTokenState(null);
        }
      } catch (err) {
        // If 401 Unauthorized, administrator simply needs to log in
        setUser(null);
        setIsAuthenticated(false);
        setCsrfTokenState(null);
      }
    } catch (err) {
      console.error('Failed to initialize authentication status:', err);
      // Fallback state on network/server errors
      setUser(null);
      setIsAuthenticated(false);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    initAuth();
  }, [initAuth]);

  const login = async (credentials: AdminLoginRequest) => {
    setIsLoading(true);
    try {
      const response = await authApi.login(credentials);
      setUser(response.user);
      setIsAuthenticated(response.authenticated);
      setCsrfTokenState(response.csrf_token);
      setSetupRequired(false);
    } catch (error) {
      setUser(null);
      setIsAuthenticated(false);
      throw error;
    } finally {
      setIsLoading(false);
    }
  };

  const setup = async (credentials: AdminSetupRequest) => {
    setIsLoading(true);
    try {
      const response = await authApi.setupAdmin(credentials);
      setUser(response.user);
      setIsAuthenticated(response.authenticated);
      setCsrfTokenState(response.csrf_token);
      setSetupRequired(false);
    } catch (error) {
      setUser(null);
      setIsAuthenticated(false);
      throw error;
    } finally {
      setIsLoading(false);
    }
  };

  const logout = async () => {
    setIsLoading(true);
    try {
      await authApi.logout();
    } catch (err) {
      // Even if the logout API fails (e.g., session already expired),
      // we reset client auth state cleanly
      if (err instanceof ApiClientError && err.status === 401) {
        // Already logged out
      } else {
        console.warn('Logout API error:', err);
      }
    } finally {
      setUser(null);
      setIsAuthenticated(false);
      setCsrfTokenState(null);
      setIsLoading(false);
    }
  };

  const refreshAuth = async () => {
    try {
      const authStatus = await authApi.getCurrentUser();
      if (authStatus.authenticated && authStatus.user) {
        setUser(authStatus.user);
        setIsAuthenticated(true);
        setCsrfTokenState(authStatus.csrf_token);
      } else {
        setUser(null);
        setIsAuthenticated(false);
        setCsrfTokenState(null);
      }
    } catch {
      setUser(null);
      setIsAuthenticated(false);
      setCsrfTokenState(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated,
        isLoading,
        setupRequired,
        csrfToken,
        login,
        setup,
        logout,
        refreshAuth,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
