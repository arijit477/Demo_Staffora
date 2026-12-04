export type EmployeeStatus =
  | 'draft'
  | 'active'
  | 'on_leave'
  | 'suspended'
  | 'terminated'
  | 'archived';

export interface EmployeeResponse {
  id: string;
  business_id: string;
  employee_code: string;
  first_name: string;
  last_name: string;
  preferred_name: string | null;
  email: string;
  phone: string | null;
  date_of_birth: string | null;
  address_line_1: string;
  address_line_2: string | null;
  city: string;
  postcode: string;
  country: string;
  emergency_contact_name: string;
  emergency_contact_relationship: string;
  emergency_contact_phone: string;
  emergency_contact_email: string | null;
  user_id: string | null;
  location_id: string | null;
  manager_employee_id: string | null;
  status: EmployeeStatus;
  job_title: string | null;
  department: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaginatedEmployeesResponse {
  items: EmployeeResponse[];
  total: number;
  page: number;
  page_size: number;
}

export interface EmployeeCreatePayload {
  first_name: string;
  last_name: string;
  preferred_name?: string;
  email: string;
  phone?: string;
  date_of_birth?: string;
  address_line_1: string;
  address_line_2?: string;
  city: string;
  postcode: string;
  country: string;
  emergency_contact_name: string;
  emergency_contact_relationship: string;
  emergency_contact_phone: string;
  emergency_contact_email?: string;
  status: 'draft' | 'active';
}

export interface EmploymentDetailsResponse {
  id: string;
  employee_id: string;
  employment_type: string;
  job_title: string;
  department: string | null;
  location_id: string | null;
  start_date: string;
  probation_end_date: string | null;
  end_date: string | null;
  working_hours_per_week: string | null;
  working_pattern: string | null;
  pay_amount: string | null;
  pay_frequency: string | null;
  salary_restricted: boolean;
  manager_employee_id: string | null;
  employment_status: string;
  updated_at: string;
}

export interface EmploymentHistoryResponse {
  id: string;
  employee_id: string;
  changed_by_user_id: string;
  change_summary: string;
  snapshot: Record<string, unknown>;
  created_at: string;
}

export interface ContractVersionResponse {
  id: string;
  contract_id: string;
  version_number: number;
  document_id: string | null;
  notes: string | null;
  created_by_user_id: string;
  created_at: string;
}

export interface ContractResponse {
  id: string;
  business_id: string;
  employee_id: string;
  title: string;
  contract_type: string;
  contract_reference: string;
  start_date: string;
  end_date: string | null;
  status: string;
  current_version: number;
  created_by_user_id: string;
  created_at: string;
  updated_at: string;
  versions: ContractVersionResponse[];
}

export interface DocumentVersionResponse {
  id: string;
  document_id: string;
  version_number: number;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  sha256_checksum: string;
  uploaded_by_user_id: string;
  created_at: string;
}

export interface DocumentResponse {
  id: string;
  business_id: string;
  employee_id: string;
  category: string;
  title: string;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  sha256_checksum: string;
  issue_date: string | null;
  expiry_date: string | null;
  current_version: number;
  status: string;
  uploaded_by_user_id: string;
  created_at: string;
  updated_at: string;
  versions: DocumentVersionResponse[];
}

export interface RightToWorkResponse {
  id: string;
  business_id: string;
  employee_id: string;
  check_date: string;
  check_method: string;
  outcome: string;
  checked_by_user_id: string;
  follow_up_date: string | null;
  expiry_date: string | null;
  evidence_document_id: string | null;
  notes: string | null;
  review_status: string;
  disclaimer: string;
  created_at: string;
  updated_at: string;
}

export interface VisaRecordResponse {
  id: string;
  business_id: string;
  employee_id: string;
  permission_category: string;
  visa_type: string;
  issue_date: string | null;
  expiry_date: string;
  review_date: string | null;
  supporting_document_id: string | null;
  status: string;
  notes: string | null;
  expiry_status: string;
  created_at: string;
  updated_at: string;
}

export interface ComplianceHistoryResponse {
  id: string;
  employee_id: string;
  record_type: string;
  record_id: string;
  action: string;
  changed_by_user_id: string;
  summary: string;
  created_at: string;
}

export interface ComplianceOverviewItem {
  record_type: 'right_to_work' | 'visa_record' | 'contract' | 'document';
  record_id: string;
  employee_id: string;
  employee_name: string;
  employee_code: string;
  title: string;
  due_date: string | null;
  status: string;
}

export interface ComplianceOverviewResponse {
  urgent: ComplianceOverviewItem[];
  upcoming: ComplianceOverviewItem[];
  attention_required: ComplianceOverviewItem[];
  planned: ComplianceOverviewItem[];
  recent_activity: ComplianceHistoryResponse[];
}

export interface ReminderResponse {
  id: string;
  business_id: string;
  employee_id: string;
  employee_name: string | null;
  title: string;
  reminder_type: string;
  related_entity_type: string | null;
  related_entity_id: string | null;
  due_date: string;
  priority: 'low' | 'medium' | 'high' | 'urgent';
  status: 'pending' | 'in_progress' | 'completed' | 'dismissed';
  is_overdue: boolean;
  assigned_to_user_id: string | null;
  completed_at: string | null;
  completed_by_user_id: string | null;
  completion_notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface HrDashboardMetricsResponse {
  total_employees: number;
  active_employees: number;
  on_leave_employees: number;
  draft_employees: number;
  contracts_expiring_soon: number;
  expired_contracts: number;
  rtw_follow_ups_due: number;
  visas_expiring_soon: number;
  expired_compliance_records: number;
  documents_requiring_review: number;
  pending_reminders: number;
  overdue_reminders: number;
}
