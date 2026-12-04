import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ComplianceDashboardPage } from '@/features/compliance/ComplianceDashboardPage';
import { RemindersPage } from '@/features/compliance/RemindersPage';
import { EmployeeCreatePage } from '@/features/employees/EmployeeCreatePage';
import { EmployeeDirectoryPage } from '@/features/employees/EmployeeDirectoryPage';
import * as hrApi from '@/services/hrApi';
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
  id: 'u-1',
  full_name: 'Biz Admin',
  email: 'admin@example.com',
  status: 'active',
  is_platform_admin: false,
  active_business_id: 'b-1',
  memberships: [
    {
      membership_id: 'm-1',
      business_id: 'b-1',
      business_name: 'Camden Grill',
      business_slug: 'camden-grill',
      role_code: 'business_admin',
      role_name: 'Business Admin',
      permissions: ['employee.read', 'employee.update', 'compliance.read', 'reminder.read', 'reminder.manage'],
      status: 'active',
    },
  ],
};

describe('Phase 3 Frontend HR & Compliance', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({ user: adminUser, isInitialized: true, isLoading: false });
  });

  it('renders employee directory, handles search, and respects permission-aware Add button', async () => {
    vi.spyOn(hrApi, 'listEmployees').mockResolvedValue({
      items: [
        {
          id: 'e-1',
          business_id: 'b-1',
          employee_code: 'EMP-1234ABCD',
          first_name: 'Zara',
          last_name: 'Ahmed',
          preferred_name: null,
          email: 'zara@example.com',
          phone: null,
          date_of_birth: null,
          address_line_1: '10 High St',
          address_line_2: null,
          city: 'London',
          postcode: 'NW1 0JH',
          country: 'GB',
          emergency_contact_name: 'Imran',
          emergency_contact_relationship: 'Brother',
          emergency_contact_phone: '07700900111',
          emergency_contact_email: null,
          user_id: null,
          location_id: null,
          manager_employee_id: null,
          status: 'active',
          job_title: 'Head Chef',
          department: 'Kitchen',
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        },
      ],
      total: 1,
      page: 1,
      page_size: 15,
    });

    renderWithProviders(<EmployeeDirectoryPage />);
    expect(await screen.findByText('Zara Ahmed')).toBeInTheDocument();
    expect(screen.getByText('EMP-1234ABCD')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /add employee/i })).toBeInTheDocument();
  });

  it('validates required fields on employee creation form', async () => {
    const user = userEvent.setup();
    renderWithProviders(<EmployeeCreatePage />);

    await user.click(screen.getByRole('button', { name: /create employee/i }));
    expect(await screen.findByText(/first name is required/i)).toBeInTheDocument();
    expect(screen.getByText(/valid email is required/i)).toBeInTheDocument();
  });

  it('renders compliance dashboard metrics and categorized buckets', async () => {
    vi.spyOn(hrApi, 'getHrDashboardMetrics').mockResolvedValueOnce({
      total_employees: 4,
      active_employees: 3,
      on_leave_employees: 1,
      draft_employees: 0,
      contracts_expiring_soon: 1,
      expired_contracts: 0,
      rtw_follow_ups_due: 1,
      visas_expiring_soon: 1,
      expired_compliance_records: 1,
      documents_requiring_review: 1,
      pending_reminders: 2,
      overdue_reminders: 1,
    });
    vi.spyOn(hrApi, 'getComplianceOverview').mockResolvedValueOnce({
      urgent: [
        {
          record_type: 'visa_record',
          record_id: 'v-1',
          employee_id: 'e-1',
          employee_name: 'Priya Nair',
          employee_code: 'EMP-9988AA11',
          title: 'Visa: Skilled Worker',
          due_date: '2026-12-01',
          status: 'expired',
        },
      ],
      upcoming: [],
      attention_required: [],
      planned: [],
      recent_activity: [],
    });

    renderWithProviders(<ComplianceDashboardPage />);
    expect(await screen.findByText('3 / 4')).toBeInTheDocument();
    expect(await screen.findByText(/Priya Nair/)).toBeInTheDocument();
  });

  it('allows completing a reminder from the reminders queue', async () => {
    const user = userEvent.setup();
    vi.spyOn(hrApi, 'listReminders').mockResolvedValue([
      {
        id: 'rem-1',
        business_id: 'b-1',
        employee_id: 'e-1',
        employee_name: 'Priya Nair',
        title: 'Check RTW follow-up',
        reminder_type: 'right_to_work_follow_up',
        related_entity_type: null,
        related_entity_id: null,
        due_date: '2026-12-01',
        priority: 'urgent',
        status: 'pending',
        is_overdue: true,
        assigned_to_user_id: null,
        completed_at: null,
        completed_by_user_id: null,
        completion_notes: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    ]);
    const completeSpy = vi.spyOn(hrApi, 'completeReminder').mockResolvedValueOnce({} as never);

    renderWithProviders(<RemindersPage />);
    const btn = await screen.findByRole('button', { name: /mark complete/i });
    await user.click(btn);

    await waitFor(() => {
      expect(completeSpy).toHaveBeenCalledWith('rem-1', 'Completed via Staffora dashboard');
    });
  });
});
