export interface AdminUser {
  id: number;
  username: string;
  created_at: string;
  last_login_at: string | null;
}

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
}

export interface MessageResponse {
  message: string;
}
