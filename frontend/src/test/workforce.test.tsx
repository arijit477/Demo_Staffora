import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AttendancePage } from '@/features/workforce/AttendancePage';
import { LeaveManagementPage } from '@/features/workforce/LeaveManagementPage';
import { SchedulePage } from '@/features/workforce/SchedulePage';
import * as hrApi from '@/services/hrApi';
import * as workforceApi from '@/services/workforceApi';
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

const managerUser: UserSummary = {
  id: 'u-mgr',
  full_name: 'Maya Patel',
  email: 'maya@example.com',
  status: 'active',
  is_platform_admin: false,
  active_business_id: 'b-1',
  memberships: [
    {
      membership_id: 'm-1',
      business_id: 'b-1',
      business_name: 'Camden Grill',
      business_slug: 'camden-grill',
      role_code: 'manager',
      role_name: 'Manager',
      permissions: [
        'employee.read',
        'schedule.read',
        'schedule.create',
        'schedule.update',
        'schedule.publish',
        'schedule.assign',
        'attendance.read',
        'attendance.clock',
        'attendance.review',
        'leave.read',
        'leave.request',
        'leave.approve',
        'leave.balance.read',
      ],
      status: 'active',
    },
  ],
};

const employeeUser: UserSummary = {
  id: 'u-emp',
  full_name: 'Samira Khan',
  email: 'samira@example.com',
  status: 'active',
  is_platform_admin: false,
  active_business_id: 'b-1',
  memberships: [
    {
      membership_id: 'm-2',
      business_id: 'b-1',
      business_name: 'Camden Grill',
      business_slug: 'camden-grill',
      role_code: 'employee',
      role_name: 'Employee',
      permissions: ['attendance.clock', 'leave.request'],
      status: 'active',
    },
  ],
};

describe('Phase 4 Frontend Workforce Management', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({ user: managerUser, isInitialized: true, isLoading: false });
  });

  it('renders weekly schedule, creates a shift, and shows Publish/Cancel for permitted roles', async () => {
    const user = userEvent.setup();
    const d = new Date();
    const day = d.getDay();
    d.setDate(d.getDate() - day + (day === 0 ? -6 : 1));
    const mondayIso = d.toISOString().slice(0, 10);

    vi.spyOn(workforceApi, 'getWeekSchedule').mockResolvedValue([
      {
        id: 'sh-1',
        business_id: 'b-1',
        location_id: null,
        employee_id: 'e-1',
        employee_name: 'Samira Khan',
        shift_type: 'regular',
        role_label: 'Head Chef',
        starts_at: `${mondayIso}T09:00:00Z`,
        ends_at: `${mondayIso}T17:00:00Z`,
        break_minutes: 30,
        status: 'draft',
        notes: null,
        created_by_user_id: 'u-mgr',
        published_at: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    ]);
    vi.spyOn(hrApi, 'listEmployees').mockResolvedValue({
      items: [
        {
          id: 'e-1',
          business_id: 'b-1',
          employee_code: 'EMP-001',
          first_name: 'Samira',
          last_name: 'Khan',
          preferred_name: null,
          email: 'samira@example.com',
          phone: null,
          date_of_birth: null,
          address_line_1: '10 High St',
          address_line_2: null,
          city: 'London',
          postcode: 'NW1 0JH',
          country: 'GB',
          emergency_contact_name: 'Ali',
          emergency_contact_relationship: 'Brother',
          emergency_contact_phone: '07700900111',
          emergency_contact_email: null,
          user_id: 'u-emp',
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
      page_size: 100,
    });
    const createSpy = vi.spyOn(workforceApi, 'createShift').mockResolvedValue({
      id: 'sh-2',
      business_id: 'b-1',
      location_id: null,
      employee_id: 'e-1',
      employee_name: 'Samira Khan',
      shift_type: 'regular',
      role_label: 'Sous Chef',
      starts_at: '2026-07-07T09:00:00Z',
      ends_at: '2026-07-07T17:00:00Z',
      break_minutes: 30,
      status: 'draft',
      notes: null,
      created_by_user_id: 'u-mgr',
      published_at: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    });

    renderWithProviders(<SchedulePage />);
    expect(await screen.findByRole('heading', { name: /weekly schedule/i })).toBeInTheDocument();
    expect(await screen.findByText(/head chef/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^publish$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^cancel$/i })).toBeInTheDocument();

    const roleInput = screen.getByPlaceholderText(/role \(e\.g\. chef\)/i);
    await user.clear(roleInput);
    await user.type(roleInput, 'Sous Chef');
    await user.click(screen.getByRole('button', { name: /add shift/i }));

    await waitFor(() => expect(createSpy).toHaveBeenCalledTimes(1));
  });

  it('handles clock-in and clock-out interactions and displays attendance history', async () => {
    const user = userEvent.setup();
    const activeSession = {
      id: 'att-2',
      business_id: 'b-1',
      employee_id: 'e-1',
      employee_name: 'Samira Khan',
      shift_id: null,
      clock_in_at: new Date().toISOString(),
      clock_out_at: null,
      original_clock_in_at: new Date().toISOString(),
      original_clock_out_at: null,
      status: 'on_time',
      notes: null,
      breaks: [],
      corrections: [],
    };
    vi.spyOn(workforceApi, 'getMyAttendance')
      .mockResolvedValueOnce([
        {
          id: 'att-1',
          business_id: 'b-1',
          employee_id: 'e-1',
          employee_name: 'Samira Khan',
          shift_id: null,
          clock_in_at: '2026-07-06T09:02:00Z',
          clock_out_at: '2026-07-06T17:00:00Z',
          original_clock_in_at: '2026-07-06T09:02:00Z',
          original_clock_out_at: '2026-07-06T17:00:00Z',
          status: 'on_time',
          notes: null,
          breaks: [],
          corrections: [],
        },
      ])
      .mockResolvedValue([activeSession]);
    vi.spyOn(workforceApi, 'listTeamAttendance').mockResolvedValue([]);
    vi.spyOn(workforceApi, 'getAttendanceDashboard').mockResolvedValue({
      scheduled_today: 4,
      clocked_in: 2,
      on_break: 0,
      late_arrivals: 1,
      missing_clock_ins: 0,
      completed_shifts: 2,
      incomplete_records: 0,
      pending_review: 0,
    });
    const clockInSpy = vi.spyOn(workforceApi, 'clockIn').mockResolvedValue({
      id: 'att-2',
      business_id: 'b-1',
      employee_id: 'e-1',
      employee_name: 'Samira Khan',
      shift_id: null,
      clock_in_at: new Date().toISOString(),
      clock_out_at: null,
      original_clock_in_at: new Date().toISOString(),
      original_clock_out_at: null,
      status: 'on_time',
      notes: null,
      breaks: [],
      corrections: [],
    });
    const clockOutSpy = vi.spyOn(workforceApi, 'clockOut').mockResolvedValue({
      id: 'att-2',
      business_id: 'b-1',
      employee_id: 'e-1',
      employee_name: 'Samira Khan',
      shift_id: null,
      clock_in_at: new Date().toISOString(),
      clock_out_at: new Date().toISOString(),
      original_clock_in_at: new Date().toISOString(),
      original_clock_out_at: new Date().toISOString(),
      status: 'on_time',
      notes: null,
      breaks: [],
      corrections: [],
    });

    renderWithProviders(<AttendancePage />);
    expect(await screen.findByRole('heading', { name: /^attendance$/i })).toBeInTheDocument();
    expect(await screen.findByText(/personal clock controls/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /clock in/i }));
    await waitFor(() => expect(clockInSpy).toHaveBeenCalledTimes(1));

    const clockOutBtn = await screen.findByRole('button', { name: /clock out/i });
    await user.click(clockOutBtn);
    await waitFor(() => expect(clockOutSpy).toHaveBeenCalledTimes(1));
  });

  it('displays leave balances, submits leave requests, and gates Approve/Reject by permission', async () => {
    const user = userEvent.setup();
    vi.spyOn(workforceApi, 'listLeaveTypes').mockResolvedValue([
      {
        id: 'lt-1',
        code: 'annual',
        name: 'Annual Leave',
        is_paid: true,
        deducts_balance: true,
        is_active: true,
      },
    ]);
    vi.spyOn(workforceApi, 'listLeaveBalances').mockResolvedValue([
      {
        id: 'lb-1',
        employee_id: 'e-1',
        employee_name: 'Samira Khan',
        leave_type_id: 'lt-1',
        leave_type_name: 'Annual Leave',
        leave_year: 2026,
        unit: 'days',
        entitled_amount: '28.00',
        carried_over_amount: '0.00',
        used_amount: '5.00',
        pending_amount: '2.00',
        remaining_amount: '23.00',
      },
    ]);
    vi.spyOn(workforceApi, 'listLeaveRequests').mockResolvedValue([
      {
        id: 'lr-1',
        employee_id: 'e-1',
        employee_name: 'Samira Khan',
        leave_type_id: 'lt-1',
        leave_type_name: 'Annual Leave',
        start_date: '2026-08-10',
        end_date: '2026-08-12',
        is_partial_day: false,
        total_days: '3.00',
        reason: 'Holiday',
        status: 'pending',
        created_at: new Date().toISOString(),
      },
    ]);
    const createLeaveSpy = vi.spyOn(workforceApi, 'createLeaveRequest').mockResolvedValue({
      id: 'lr-2',
      employee_id: 'e-1',
      employee_name: 'Samira Khan',
      leave_type_id: 'lt-1',
      leave_type_name: 'Annual Leave',
      start_date: '2026-09-01',
      end_date: '2026-09-02',
      is_partial_day: false,
      total_days: '2.00',
      reason: 'Break',
      status: 'pending',
      created_at: new Date().toISOString(),
    });
    const approveSpy = vi.spyOn(workforceApi, 'approveLeaveRequest').mockResolvedValue({
      id: 'lr-1',
      employee_id: 'e-1',
      employee_name: 'Samira Khan',
      leave_type_id: 'lt-1',
      leave_type_name: 'Annual Leave',
      start_date: '2026-08-10',
      end_date: '2026-08-12',
      is_partial_day: false,
      total_days: '3.00',
      reason: 'Holiday',
      status: 'approved',
      created_at: new Date().toISOString(),
    });

    const { unmount } = renderWithProviders(<LeaveManagementPage />);
    expect(await screen.findByRole('heading', { name: /leave management/i })).toBeInTheDocument();
    expect(await screen.findByText(/23\.00/)).toBeInTheDocument();
    expect(screen.getByText(/days remaining/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^approve$/i })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^reject$/i })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /^approve$/i }));
    expect(approveSpy).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button', {name:'Confirm approval'}));
    await waitFor(() => expect(approveSpy).toHaveBeenCalledWith('lr-1'));

    await user.type(screen.getByLabelText(/start date/i), '2026-09-01');
    await user.type(screen.getByLabelText(/end date/i), '2026-09-02');
    await user.click(screen.getByRole('button', { name: /submit request/i }));
    await waitFor(() => expect(createLeaveSpy).toHaveBeenCalledTimes(1));

    // Employee without leave.approve should NOT see Approve/Reject buttons
    unmount();
    useAuthStore.setState({ user: employeeUser, isInitialized: true, isLoading: false });
    renderWithProviders(<LeaveManagementPage />);
    expect(await screen.findByRole('heading', { name: /leave management/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /^approve$/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /^reject$/i })).not.toBeInTheDocument();
  });
});
