import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { BillingPage } from '@/features/billing/BillingPage';
import { NotificationPreferencesPage } from '@/features/notifications/NotificationPreferencesPage';
import { NotificationsPage } from '@/features/notifications/NotificationsPage';
import * as billingApi from '@/services/billingApi';
import * as notificationsApi from '@/services/notificationsApi';
import { useAuthStore } from '@/stores/authStore';
import type { UserSummary } from '@/types/auth';

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

const adminUser: UserSummary = {
  id: 'u-admin',
  full_name: 'Biz Admin',
  email: 'admin@example.com',
  status: 'active',
  is_platform_admin: false,
  active_business_id: 'b-1',
  memberships: [
    {
      membership_id: 'm-1',
      business_id: 'b-1',
      business_name: 'Soho Bistro',
      business_slug: 'soho-bistro',
      role_code: 'business_admin',
      role_name: 'Business Admin',
      permissions: [
        'billing.read',
        'billing.manage',
        'notification.read',
        'notification.preferences.update',
      ],
      status: 'active',
    },
  ],
};

const employeeUser: UserSummary = {
  id: 'u-emp',
  full_name: 'Staff Member',
  email: 'staff@example.com',
  status: 'active',
  is_platform_admin: false,
  active_business_id: 'b-1',
  memberships: [
    {
      membership_id: 'm-2',
      business_id: 'b-1',
      business_name: 'Soho Bistro',
      business_slug: 'soho-bistro',
      role_code: 'employee',
      role_name: 'Employee',
      permissions: ['notification.read', 'notification.preferences.update'],
      status: 'active',
    },
  ],
};

describe('Phase 5 Frontend Billing & Notifications', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({ user: adminUser, isInitialized: true, isLoading: false });
  });

  it('renders billing plans, starts test checkout, and hides manage controls without billing.manage', async () => {
    const user = userEvent.setup();
    vi.spyOn(billingApi, 'getSubscription').mockResolvedValue({
      id: 'sub-1',
      business_id: 'b-1',
      plan_id: 'p-1',
      plan_code: 'starter_test',
      plan_name: 'Starter (Test Plan)',
      status: 'trialing',
      billing_interval: 'monthly',
      current_period_start: null,
      current_period_end: null,
      cancel_at_period_end: false,
      cancelled_at: null,
      employee_limit: 15,
      location_limit: 1,
      feature_entitlements: { workforce: true },
      is_test_mode: true,
    });
    vi.spyOn(billingApi, 'listPlans').mockResolvedValue([
      {
        id: 'p-1',
        code: 'starter_test',
        name: 'Starter (Test Plan)',
        description: 'Test starter plan',
        monthly_price_gbp: '0.00',
        annual_price_gbp: '0.00',
        currency: 'GBP',
        employee_limit: 15,
        location_limit: 1,
        feature_entitlements: { workforce: true },
        stripe_product_id: 'prod_test_starter',
        stripe_monthly_price_id: 'price_test_starter_monthly',
        stripe_annual_price_id: 'price_test_starter_annual',
        is_active: true,
        is_test_plan: true,
      },
    ]);
    vi.spyOn(billingApi, 'listInvoices').mockResolvedValue([]);
    vi.spyOn(billingApi, 'listBillingHistory').mockResolvedValue([]);
    const checkoutSpy = vi.spyOn(billingApi, 'startCheckout').mockResolvedValue({
      checkout_session_id: 'cs_test_123',
      checkout_url: 'http://localhost:5173/billing/success?mock=true',
      stripe_customer_id: 'cus_test_123',
      mode: 'test_mock',
    });

    const { unmount } = renderWithProviders(<BillingPage />);
    expect(await screen.findByRole('heading', { name: /billing & subscription/i })).toBeInTheDocument();
    expect(await screen.findByRole('heading', { name: /starter \(test plan\)/i })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /start checkout/i }));
    await waitFor(() => expect(checkoutSpy).toHaveBeenCalledTimes(1));
    expect(await screen.findByText(/cs_test_123/)).toBeInTheDocument();

    unmount();
    useAuthStore.setState({ user: employeeUser, isInitialized: true, isLoading: false });
    renderWithProviders(<BillingPage />);
    expect(await screen.findByRole('heading', { name: /billing & subscription/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /start checkout/i })).not.toBeInTheDocument();
  });

  it('renders notification centre, marks notifications read, and shows SMS opt-out state', async () => {
    const user = userEvent.setup();
    vi.spyOn(notificationsApi, 'listNotifications').mockResolvedValue({
      items: [
        {
          id: 'n-1',
          business_id: 'b-1',
          recipient_user_id: 'u-admin',
          notification_type: 'shift.published',
          category: 'workforce',
          title: 'New Shift Published',
          message: 'A shift has been published on your rota.',
          related_entity_type: 'shift',
          related_entity_id: 'sh-1',
          is_read: false,
          read_at: null,
          created_at: new Date().toISOString(),
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
      unread_count: 1,
    });
    const markReadSpy = vi.spyOn(notificationsApi, 'markNotificationRead').mockResolvedValue({
      id: 'n-1',
      business_id: 'b-1',
      recipient_user_id: 'u-admin',
      notification_type: 'shift.published',
      category: 'workforce',
      title: 'New Shift Published',
      message: 'A shift has been published on your rota.',
      related_entity_type: 'shift',
      related_entity_id: 'sh-1',
      is_read: true,
      read_at: new Date().toISOString(),
      created_at: new Date().toISOString(),
    });

    const { unmount } = renderWithProviders(<NotificationsPage />);
    expect(await screen.findByRole('heading', { name: /^notifications$/i })).toBeInTheDocument();
    expect(await screen.findByText('New Shift Published')).toBeInTheDocument();
    expect(screen.getByText('1 unread')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /^mark read$/i }));
    await waitFor(() => expect(markReadSpy).toHaveBeenCalledWith('n-1'));

    unmount();
    vi.spyOn(notificationsApi, 'getNotificationPreferences').mockResolvedValue({
      id: 'pref-1',
      business_id: 'b-1',
      user_id: 'u-admin',
      email_enabled: true,
      sms_enabled: false,
      in_app_enabled: true,
      sms_opted_out: true,
      sms_opted_out_at: new Date().toISOString(),
      phone_verified: false,
      category_preferences: { workforce: true },
      quiet_hours_start: null,
      quiet_hours_end: null,
    });
    renderWithProviders(<NotificationPreferencesPage />);
    expect(await screen.findByRole('heading', { name: /notification preferences/i })).toBeInTheDocument();
    expect(await screen.findByText('Opted Out')).toBeInTheDocument();
  });
});
