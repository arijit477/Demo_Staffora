import { apiGet, apiPost, setCsrfToken } from '@/services/apiClient';
import type {
  AuthResponse,
  LoginPayload,
  RegisterPayload,
  UserSummary,
} from '@/types/auth';

export async function registerAccount(payload: RegisterPayload): Promise<UserSummary> {
  return apiPost<UserSummary>('/auth/register', payload);
}

export async function loginAccount(payload: LoginPayload): Promise<AuthResponse> {
  const res = await apiPost<AuthResponse>('/auth/login', payload);
  setCsrfToken(res.csrf_token);
  return res;
}

export async function fetchCurrentUser(): Promise<UserSummary> {
  return apiGet<UserSummary>('/auth/me');
}

export async function logoutAccount(): Promise<void> {
  await apiPost<{ message: string }>('/auth/logout');
  setCsrfToken(null);
}

export async function logoutAllAccounts(): Promise<void> {
  await apiPost<{ message: string }>('/auth/logout-all');
  setCsrfToken(null);
}
