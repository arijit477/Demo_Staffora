import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AppRouter } from '@/app/router/AppRouter';
import { BusinessSelector } from '@/features/businesses/BusinessSelector';
import { LoginPage } from '@/features/auth/LoginPage';
import { RegisterPage } from '@/features/auth/RegisterPage';
import { ApiClientError } from '@/services/apiClient';
import * as authApi from '@/services/authApi';
import * as businessApi from '@/services/businessApi';
import { useAuthStore } from '@/stores/authStore';
import type { UserSummary } from '@/types/auth';

function renderWithProviders(ui: React.ReactElement, initialEntries: string[] = ['/']) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

const sampleUser: UserSummary = {
  id: 'u-1',
  full_name: 'Amina Patel',
  email: 'amina@example.com',
  status: 'active',
  is_platform_admin: false,
  active_business_id: 'b-1',
  memberships: [
    {
      membership_id: 'm-1',
      business_id: 'b-1',
      business_name: 'Camden Spice',
      business_slug: 'camden-spice',
      role_code: 'business_admin',
      role_name: 'Business Admin',
      permissions: ['business.read', 'business.update', 'membership.read'],
      status: 'active',
    },
    {
      membership_id: 'm-2',
      business_id: 'b-2',
      business_name: 'Soho Cuts',
      business_slug: 'soho-cuts',
      role_code: 'manager',
      role_name: 'Manager',
      permissions: ['business.read', 'membership.read'],
      status: 'active',
    },
  ],
};

describe('Phase 2 Frontend Auth & Multi-Tenancy', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({ user: null, isInitialized: true, isLoading: false });
  });

  it('validates login form inputs and displays API errors safely', async () => {
    const user = userEvent.setup();
    vi.spyOn(authApi, 'loginAccount').mockRejectedValueOnce(
      new ApiClientError('http', 'Invalid email or password.', 401)
    );

    renderWithProviders(<LoginPage />, ['/login']);

    await user.click(screen.getByRole('button', { name: /sign in/i }));
    expect(await screen.findByText(/valid email address/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/email address/i), 'amina@example.com');
    await user.type(screen.getByLabelText(/^password$/i), 'WrongPass#123');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password.');
  });

  it('renders demo quick-fill buttons for all roles and fills credentials', async () => {
    const user = userEvent.setup();
    renderWithProviders(<LoginPage />, ['/login']);

    const roleExpectations = [
      ['Business Admin', 'owner@camdengrill.example.com'],
      ['Manager', 'manager@camdengrill.example.com'],
      ['Employee', 'staff@camdengrill.example.com'],
      ['Super Admin', 'superadmin@staffora.example.com'],
    ] as const;

    for (const [label, email] of roleExpectations) {
      await user.click(screen.getByRole('button', { name: label }));
      expect(screen.getByLabelText(/email address/i)).toHaveValue(email);
      expect(screen.getByLabelText(/^password$/i)).toHaveValue('StafforaDemo#2026');
    }
  });

  it('validates registration password strength and confirmation match', async () => {
    const user = userEvent.setup();
    renderWithProviders(<RegisterPage />, ['/register']);

    await user.type(screen.getByLabelText(/full name/i), 'Amina Patel');
    await user.type(screen.getByLabelText(/email address/i), 'amina@example.com');
    await user.type(screen.getByLabelText(/^password$/i), 'weak');
    await user.type(screen.getByLabelText(/confirm password/i), 'different');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    expect(await screen.findByText(/at least 10 characters/i)).toBeInTheDocument();
    expect(screen.getByText(/passwords do not match/i)).toBeInTheDocument();
  });

  it('redirects unauthenticated users to /login and restores authenticated session', async () => {
    const fetchMeSpy = vi.spyOn(authApi, 'fetchCurrentUser').mockRejectedValueOnce(new Error('401'));
    renderWithProviders(<AppRouter />, ['/']);

    expect(await screen.findByText(/sign in to your account/i)).toBeInTheDocument();
    expect(fetchMeSpy).toHaveBeenCalled();

    // Restore session
    fetchMeSpy.mockResolvedValueOnce(sampleUser);
    await useAuthStore.getState().initializeAuth();
    expect(useAuthStore.getState().user?.email).toBe('amina@example.com');
  });

  it('switches active business via backend API and handles logout', async () => {
    const user = userEvent.setup();
    useAuthStore.setState({ user: sampleUser, isInitialized: true, isLoading: false });

    const switchSpy = vi.spyOn(businessApi, 'switchActiveBusiness').mockResolvedValueOnce({
      active_business: {
        id: 'b-2',
        name: 'Soho Cuts',
        slug: 'soho-cuts',
        business_type: 'Barbershop',
        business_email: 'soho@example.com',
        contact_number: null,
        address_line_1: '14 Brewer St',
        city: 'London',
        postcode: 'W1F 0SH',
        country: 'GB',
        timezone: 'Europe/London',
        status: 'active',
        role_code: 'manager',
        created_at: new Date().toISOString(),
      },
      role_code: 'manager',
      role_name: 'Manager',
      permissions: ['business.read'],
      access_token: 'new-token',
    });
    vi.spyOn(authApi, 'fetchCurrentUser').mockResolvedValueOnce({
      ...sampleUser,
      active_business_id: 'b-2',
    });

    renderWithProviders(<BusinessSelector />);
    const select = screen.getByLabelText(/active business/i);
    await user.selectOptions(select, 'b-2');

    await waitFor(() => {
      expect(switchSpy).toHaveBeenCalledWith('b-2');
      expect(useAuthStore.getState().user?.active_business_id).toBe('b-2');
    });

    const logoutSpy = vi.spyOn(authApi, 'logoutAccount').mockResolvedValueOnce();
    await useAuthStore.getState().logout();
    expect(logoutSpy).toHaveBeenCalled();
    expect(useAuthStore.getState().user).toBeNull();
  });
});
