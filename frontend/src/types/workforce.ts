export interface WorkforceSettingsResponse {
  business_id: string;
  default_timezone: string;
  week_start_day: number;
  max_weekly_hours: string;
  min_rest_hours_between_shifts: string;
  max_shift_duration_hours: string;
  default_break_minutes: number;
  publish_notice_hours: number;
  late_grace_minutes: number;
  allow_multiple_breaks: boolean;
  leave_year_start_month: number;
}

export interface ShiftResponse {
  id: string;
  business_id: string;
  location_id: string | null;
  employee_id: string | null;
  employee_name: string | null;
  shift_type: string;
  role_label: string;
  starts_at: string;
  ends_at: string;
  break_minutes: number;
  status: string;
  notes: string | null;
  created_by_user_id: string;
  published_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AvailabilityResponse {
  id: string;
  business_id: string;
  employee_id: string;
  day_of_week: number | null;
  specific_date: string | null;
  is_available: boolean;
  preferred_start_time: string | null;
  preferred_end_time: string | null;
  notes: string | null;
  created_at: string;
}

export interface AttendanceBreakResponse {
  id: string;
  started_at: string;
  ended_at: string | null;
  is_paid: boolean;
}

export interface AttendanceCorrectionResponse {
  id: string;
  field_name: string;
  original_value: string | null;
  corrected_value: string;
  reason: string;
  created_at: string;
}

export interface AttendanceSessionResponse {
  id: string;
  business_id: string;
  employee_id: string;
  employee_name: string | null;
  shift_id: string | null;
  clock_in_at: string;
  clock_out_at: string | null;
  original_clock_in_at: string;
  original_clock_out_at: string | null;
  status: string;
  notes: string | null;
  breaks: AttendanceBreakResponse[];
  corrections: AttendanceCorrectionResponse[];
}

export interface AttendanceDashboardResponse {
  scheduled_today: number;
  clocked_in: number;
  on_break: number;
  late_arrivals: number;
  missing_clock_ins: number;
  completed_shifts: number;
  incomplete_records: number;
  pending_review: number;
}

export interface LeaveTypeResponse {
  id: string;
  code: string;
  name: string;
  is_paid: boolean;
  deducts_balance: boolean;
  is_active: boolean;
}

export interface LeaveRequestResponse {
  id: string;
  employee_id: string;
  employee_name: string | null;
  leave_type_id: string;
  leave_type_name: string | null;
  start_date: string;
  end_date: string;
  is_partial_day: boolean;
  total_days: string;
  reason: string | null;
  status: string;
  created_at: string;
}

export interface LeaveBalanceResponse {
  id: string;
  employee_id: string;
  employee_name: string | null;
  leave_type_id: string;
  leave_type_name: string | null;
  leave_year: number;
  unit: string;
  entitled_amount: string;
  carried_over_amount: string;
  used_amount: string;
  pending_amount: string;
  remaining_amount: string;
}

export interface LeaveOverviewResponse {
  pending_requests: number;
  approved_today: number;
  upcoming_approved: number;
}
