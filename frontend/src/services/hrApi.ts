import {
  apiDownloadBlob,
  apiGet,
  apiPatch,
  apiPost,
  apiPostForm,
  apiPut,
} from '@/services/apiClient';
import type {
  ComplianceHistoryResponse,
  ComplianceOverviewResponse,
  ContractResponse,
  DocumentResponse,
  EmployeeCreatePayload,
  EmployeeResponse,
  EmployeeStatus,
  EmploymentDetailsResponse,
  EmploymentHistoryResponse,
  HrDashboardMetricsResponse,
  PaginatedEmployeesResponse,
  ReminderResponse,
  RightToWorkResponse,
  VisaRecordResponse,
} from '@/types/hr';

export async function listEmployees(params: {
  search?: string;
  status?: string;
  page?: number;
  page_size?: number;
}): Promise<PaginatedEmployeesResponse> {
  const qs = new URLSearchParams();
  if (params.search) qs.set('search', params.search);
  if (params.status) qs.set('status', params.status);
  qs.set('page', String(params.page ?? 1));
  qs.set('page_size', String(params.page_size ?? 20));
  return apiGet<PaginatedEmployeesResponse>(`/employees?${qs.toString()}`);
}

export async function createEmployee(
  payload: EmployeeCreatePayload
): Promise<EmployeeResponse> {
  return apiPost<EmployeeResponse>('/employees', payload);
}

export async function getEmployee(
  employeeId: string
): Promise<EmployeeResponse> {
  return apiGet<EmployeeResponse>(`/employees/${employeeId}`);
}

export async function updateEmployeeStatus(
  employeeId: string,
  status: EmployeeStatus
): Promise<EmployeeResponse> {
  return apiPatch<EmployeeResponse>(`/employees/${employeeId}/status`, {
    status,
  });
}

export async function getEmploymentDetails(
  employeeId: string
): Promise<EmploymentDetailsResponse> {
  return apiGet<EmploymentDetailsResponse>(
    `/employees/${employeeId}/employment`
  );
}

export async function upsertEmploymentDetails(
  employeeId: string,
  payload: Record<string, unknown>
): Promise<EmploymentDetailsResponse> {
  return apiPut<EmploymentDetailsResponse>(
    `/employees/${employeeId}/employment`,
    payload
  );
}

export async function listEmploymentHistory(
  employeeId: string
): Promise<EmploymentHistoryResponse[]> {
  return apiGet<EmploymentHistoryResponse[]>(
    `/employees/${employeeId}/history`
  );
}

export async function listEmployeeContracts(
  employeeId: string
): Promise<ContractResponse[]> {
  return apiGet<ContractResponse[]>(`/employees/${employeeId}/contracts`);
}

export async function createEmployeeContract(
  employeeId: string,
  payload: {
    title: string;
    contract_type: string;
    start_date: string;
    end_date?: string;
    status: 'draft' | 'active';
    notes?: string;
  }
): Promise<ContractResponse> {
  return apiPost<ContractResponse>(
    `/employees/${employeeId}/contracts`,
    payload
  );
}

export async function archiveContract(
  contractId: string
): Promise<ContractResponse> {
  return apiPost<ContractResponse>(`/contracts/${contractId}/archive`);
}

export async function listEmployeeDocuments(
  employeeId: string,
  category?: string
): Promise<DocumentResponse[]> {
  const qs = category ? `?category=${encodeURIComponent(category)}` : '';
  return apiGet<DocumentResponse[]>(`/employees/${employeeId}/documents${qs}`);
}

export async function uploadEmployeeDocument(
  employeeId: string,
  formData: FormData
): Promise<DocumentResponse> {
  return apiPostForm<DocumentResponse>(
    `/employees/${employeeId}/documents`,
    formData
  );
}

export async function downloadDocumentBlob(documentId: string): Promise<Blob> {
  return apiDownloadBlob(`/documents/${documentId}/download`);
}

export async function archiveDocument(
  documentId: string
): Promise<DocumentResponse> {
  return apiPost<DocumentResponse>(`/documents/${documentId}/archive`);
}

export async function listRightToWork(
  employeeId: string
): Promise<RightToWorkResponse[]> {
  return apiGet<RightToWorkResponse[]>(
    `/employees/${employeeId}/right-to-work`
  );
}

export async function createRightToWork(
  employeeId: string,
  payload: {
    check_date: string;
    check_method: string;
    outcome: string;
    follow_up_date?: string;
    expiry_date?: string;
    notes?: string;
  }
): Promise<RightToWorkResponse> {
  return apiPost<RightToWorkResponse>(
    `/employees/${employeeId}/right-to-work`,
    payload
  );
}

export async function listVisaRecords(
  employeeId: string
): Promise<VisaRecordResponse[]> {
  return apiGet<VisaRecordResponse[]>(`/employees/${employeeId}/visa-records`);
}

export async function createVisaRecord(
  employeeId: string,
  payload: {
    permission_category: string;
    visa_type: string;
    issue_date?: string;
    expiry_date: string;
    review_date?: string;
    notes?: string;
  }
): Promise<VisaRecordResponse> {
  return apiPost<VisaRecordResponse>(
    `/employees/${employeeId}/visa-records`,
    payload
  );
}

export async function listComplianceHistory(
  employeeId: string
): Promise<ComplianceHistoryResponse[]> {
  return apiGet<ComplianceHistoryResponse[]>(
    `/employees/${employeeId}/compliance-history`
  );
}

export async function getComplianceOverview(): Promise<ComplianceOverviewResponse> {
  return apiGet<ComplianceOverviewResponse>('/compliance/overview');
}

export async function getHrDashboardMetrics(): Promise<HrDashboardMetricsResponse> {
  return apiGet<HrDashboardMetricsResponse>('/dashboard/hr-overview');
}

export async function listReminders(params?: {
  status?: string;
  overdue_only?: boolean;
}): Promise<ReminderResponse[]> {
  const qs = new URLSearchParams();
  if (params?.status) qs.set('status', params.status);
  if (params?.overdue_only) qs.set('overdue_only', 'true');
  const q = qs.toString();
  return apiGet<ReminderResponse[]>(`/reminders${q ? `?${q}` : ''}`);
}

export async function createReminder(payload: {
  employee_id: string;
  title: string;
  reminder_type: string;
  due_date: string;
  priority: string;
}): Promise<ReminderResponse> {
  return apiPost<ReminderResponse>('/reminders', payload);
}

export async function completeReminder(
  reminderId: string,
  completionNotes?: string
): Promise<ReminderResponse> {
  return apiPost<ReminderResponse>(`/reminders/${reminderId}/complete`, {
    completion_notes: completionNotes || null,
  });
}

export function updateEmployeeContact(
  id: string,
  payload: Pick<
    EmployeeResponse,
    'first_name' | 'last_name' | 'email' | 'phone'
  >
): Promise<EmployeeResponse> {
  return apiPatch<EmployeeResponse>(`/employees/${id}`, payload);
}

export function updateContract(
  id: string,
  payload: {
    title: string;
    contract_type: string;
    start_date: string;
    end_date?: string | null;
  }
): Promise<ContractResponse> {
  return apiPatch<ContractResponse>(`/contracts/${id}`, payload);
}
