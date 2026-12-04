import { apiGet, apiPatch, apiPost } from '@/services/apiClient';
import type {
  AttendanceDashboardResponse,
  AttendanceSessionResponse,
  AvailabilityResponse,
  LeaveBalanceResponse,
  LeaveOverviewResponse,
  LeaveRequestResponse,
  LeaveTypeResponse,
  ShiftResponse,
  WorkforceSettingsResponse,
} from '@/types/workforce';

export async function getWorkforceSettings(): Promise<WorkforceSettingsResponse> {
  return apiGet<WorkforceSettingsResponse>('/workforce/settings');
}

export async function updateWorkforceSettings(
  payload: Partial<WorkforceSettingsResponse>
): Promise<WorkforceSettingsResponse> {
  return apiPatch<WorkforceSettingsResponse>('/workforce/settings', payload);
}

export async function getWeekSchedule(params: {
  week_start: string;
  employee_id?: string;
}): Promise<ShiftResponse[]> {
  const qs = new URLSearchParams({ week_start: params.week_start });
  if (params.employee_id) qs.set('employee_id', params.employee_id);
  return apiGet<ShiftResponse[]>(`/schedules/week?${qs.toString()}`);
}

export async function createShift(payload: {
  employee_id?: string;
  shift_type: string;
  role_label: string;
  starts_at: string;
  ends_at: string;
  break_minutes: number;
  acknowledge_warnings?: boolean;
}): Promise<ShiftResponse> {
  return apiPost<ShiftResponse>('/shifts', payload);
}

export async function publishShift(shiftId: string): Promise<ShiftResponse> {
  return apiPost<ShiftResponse>(`/shifts/${shiftId}/publish`);
}

export async function cancelShift(shiftId: string): Promise<ShiftResponse> {
  return apiPost<ShiftResponse>(`/shifts/${shiftId}/cancel`);
}

export async function listAvailability(): Promise<AvailabilityResponse[]> {
  return apiGet<AvailabilityResponse[]>('/availability');
}

export async function createAvailability(payload: {
  day_of_week?: number;
  specific_date?: string;
  is_available: boolean;
  notes?: string;
}): Promise<AvailabilityResponse> {
  return apiPost<AvailabilityResponse>('/availability', payload);
}

export async function clockIn(
  shiftId?: string
): Promise<AttendanceSessionResponse> {
  return apiPost<AttendanceSessionResponse>('/attendance/clock-in', {
    shift_id: shiftId,
  });
}

export async function clockOut(): Promise<AttendanceSessionResponse> {
  return apiPost<AttendanceSessionResponse>('/attendance/clock-out');
}

export async function startBreak(): Promise<AttendanceSessionResponse> {
  return apiPost<AttendanceSessionResponse>('/attendance/break-start');
}

export async function endBreak(): Promise<AttendanceSessionResponse> {
  return apiPost<AttendanceSessionResponse>('/attendance/break-end');
}

export async function getMyAttendance(): Promise<AttendanceSessionResponse[]> {
  return apiGet<AttendanceSessionResponse[]>('/attendance/me');
}

export async function listTeamAttendance(): Promise<
  AttendanceSessionResponse[]
> {
  return apiGet<AttendanceSessionResponse[]>('/attendance');
}

export async function getAttendanceDashboard(): Promise<AttendanceDashboardResponse> {
  return apiGet<AttendanceDashboardResponse>('/attendance/dashboard');
}

export async function listLeaveTypes(): Promise<LeaveTypeResponse[]> {
  return apiGet<LeaveTypeResponse[]>('/leave/types');
}

export async function listLeaveRequests(): Promise<LeaveRequestResponse[]> {
  return apiGet<LeaveRequestResponse[]>('/leave/requests');
}

export async function createLeaveRequest(payload: {
  leave_type_id: string;
  start_date: string;
  end_date: string;
  is_partial_day?: boolean;
  reason?: string;
}): Promise<LeaveRequestResponse> {
  return apiPost<LeaveRequestResponse>('/leave/requests', payload);
}

export async function approveLeaveRequest(
  requestId: string,
  notes?: string
): Promise<LeaveRequestResponse> {
  return apiPost<LeaveRequestResponse>(`/leave/requests/${requestId}/approve`, {
    decision_notes: notes,
  });
}

export async function rejectLeaveRequest(
  requestId: string,
  notes?: string
): Promise<LeaveRequestResponse> {
  return apiPost<LeaveRequestResponse>(`/leave/requests/${requestId}/reject`, {
    decision_notes: notes,
  });
}

export async function listLeaveBalances(): Promise<LeaveBalanceResponse[]> {
  return apiGet<LeaveBalanceResponse[]>('/leave/balances');
}

export async function getLeaveOverview(): Promise<LeaveOverviewResponse> {
  return apiGet<LeaveOverviewResponse>('/leave/overview');
}

export function updateShift(
  id: string,
  payload: { role_label: string; starts_at: string; ends_at: string }
): Promise<ShiftResponse> {
  return apiPatch<ShiftResponse>(`/shifts/${id}`, payload);
}

export function correctAttendance(
  id: string,
  payload: { clock_in_at?: string; clock_out_at?: string; reason: string }
): Promise<AttendanceSessionResponse> {
  return apiPost<AttendanceSessionResponse>(
    `/attendance/${id}/corrections`,
    payload
  );
}
