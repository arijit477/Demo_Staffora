import { create } from 'zustand';
import {
  fetchCurrentUser,
  loginAccount,
  logoutAccount,
  logoutAllAccounts,
} from '@/services/authApi';
import { switchActiveBusiness } from '@/services/businessApi';
import type { LoginPayload, MembershipSummary, UserSummary } from '@/types/auth';

interface AuthState {
  user: UserSummary | null;
  isInitialized: boolean;
  isLoading: boolean;
  initializeAuth: () => Promise<void>;
  login: (payload: LoginPayload) => Promise<UserSummary>;
  logout: () => Promise<void>;
  logoutAll: () => Promise<void>;
  refreshUser: () => Promise<UserSummary | null>;
  switchBusiness: (businessId: string) => Promise<void>;
  getActiveMembership: () => MembershipSummary | null;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  isInitialized: false,
  isLoading: false,

  initializeAuth: async () => {
    set({ isLoading: true });
    try {
      const user = await fetchCurrentUser();
      set({ user, isInitialized: true, isLoading: false });
    } catch {
      set({ user: null, isInitialized: true, isLoading: false });
    }
  },

  login: async (payload) => {
    set({ isLoading: true });
    try {
      const res = await loginAccount(payload);
      set({ user: res.user, isInitialized: true, isLoading: false });
      return res.user;
    } catch (err) {
      set({ isLoading: false });
      throw err;
    }
  },

  logout: async () => {
    try {
      await logoutAccount();
    } finally {
      set({ user: null, isInitialized: true });
    }
  },

  logoutAll: async () => {
    try {
      await logoutAllAccounts();
    } finally {
      set({ user: null, isInitialized: true });
    }
  },

  refreshUser: async () => {
    try {
      const user = await fetchCurrentUser();
      set({ user, isInitialized: true });
      return user;
    } catch {
      set({ user: null, isInitialized: true });
      return null;
    }
  },

  switchBusiness: async (businessId: string) => {
    await switchActiveBusiness(businessId);
    const updated = await fetchCurrentUser();
    set({ user: updated });
  },

  getActiveMembership: () => {
    const { user } = get();
    if (!user || !user.active_business_id) return null;
    return user.memberships.find((m) => m.business_id === user.active_business_id) ?? null;
  },
}));
