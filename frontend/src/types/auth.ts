export type UserRole = 'ADMIN' | 'OPERATOR' | 'DEVELOPER' | 'DEMO';

export interface AdminUser {
  id: number;
  username: string;
  email?: string | null;
  role?: UserRole;
  is_active?: boolean;
  full_name?: string | null;
  created_at: string;
  updated_at?: string;
  last_login_at: string | null;
}

export type User = AdminUser;

export interface SetupStatusResponse {
  setup_required: boolean;
}

export interface AuthStatusResponse {
  authenticated: boolean;
  user: AdminUser | null;
  csrf_token: string | null;
}

export interface AdminLoginRequest {
  username: string;
  password: string;
}

export interface AdminSetupRequest {
  username: string;
  password: string;
  full_name?: string | null;
  email?: string | null;
}

export interface UserRegisterRequest {
  full_name: string;
  username: string;
  email: string;
  password: string;
  confirm_password: string;
}

export interface MessageResponse {
  message: string;
}
