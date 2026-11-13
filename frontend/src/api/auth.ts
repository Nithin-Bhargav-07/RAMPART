import { apiClient, setCsrfToken } from './client';
import type {
  AdminLoginRequest,
  AdminSetupRequest,
  AuthStatusResponse,
  MessageResponse,
  SetupStatusResponse,
  UserRegisterRequest,
} from '../types/auth';

export async function getSetupStatus(): Promise<SetupStatusResponse> {
  return apiClient<SetupStatusResponse>('/api/v1/auth/setup-status');
}

export async function setupAdmin(
  credentials: AdminSetupRequest
): Promise<AuthStatusResponse> {
  const response = await apiClient<AuthStatusResponse>('/api/v1/auth/setup', {
    method: 'POST',
    body: JSON.stringify(credentials),
  });
  if (response.csrf_token) {
    setCsrfToken(response.csrf_token);
  }
  return response;
}

export async function register(
  payload: UserRegisterRequest
): Promise<AuthStatusResponse> {
  const response = await apiClient<AuthStatusResponse>('/api/v1/auth/register', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
  if (response.csrf_token) {
    setCsrfToken(response.csrf_token);
  }
  return response;
}

export async function login(
  credentials: AdminLoginRequest
): Promise<AuthStatusResponse> {
  const response = await apiClient<AuthStatusResponse>('/api/v1/auth/login', {
    method: 'POST',
    body: JSON.stringify(credentials),
  });
  if (response.csrf_token) {
    setCsrfToken(response.csrf_token);
  }
  return response;
}

export async function getCurrentUser(): Promise<AuthStatusResponse> {
  const response = await apiClient<AuthStatusResponse>('/api/v1/auth/me');
  if (response.csrf_token) {
    setCsrfToken(response.csrf_token);
  }
  return response;
}

export async function logout(): Promise<MessageResponse> {
  try {
    const response = await apiClient<MessageResponse>('/api/v1/auth/logout', {
      method: 'POST',
    });
    setCsrfToken(null);
    return response;
  } catch (error) {
    setCsrfToken(null);
    throw error;
  }
}

export async function changePassword(payload: {
  current_password: string;
  new_password: string;
}): Promise<MessageResponse> {
  return apiClient<MessageResponse>('/api/v1/auth/password', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}
