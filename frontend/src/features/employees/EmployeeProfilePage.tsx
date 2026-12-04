import { QueryFeedback } from '@/components/ui/QueryFeedback';
import { toast } from 'sonner';
import { ContractEditor } from './ContractEditor';
import type { ContractResponse } from '@/types/hr';
import { EmployeeContactEditor } from './EmployeeContactEditor';
import { Button } from '@/components/ui/Button';
import { displayDate } from '@/utils/ukDate';
import { Loader } from '@/components/ui/Loader';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Download, Upload } from 'lucide-react';
import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import {
  archiveDocument,
  createRightToWork,
  createVisaRecord,
  downloadDocumentBlob,
  getEmployee,
  getEmploymentDetails,
  listComplianceHistory,
  listEmployeeContracts,
  listEmployeeDocuments,
  listEmploymentHistory,
  listRightToWork,
  listVisaRecords,
  uploadEmployeeDocument,
  upsertEmploymentDetails,
} from '@/services/hrApi';
import { useAuthStore } from '@/stores/authStore';

type ProfileTab =
  | 'overview'
  | 'employment'
  | 'contracts'
  | 'documents'
  | 'rtw'
  | 'visas'
  | 'history';

export function EmployeeProfilePage() {
  const { employeeId } = useParams<{ employeeId: string }>();
  const id = employeeId!;
  const queryClient = useQueryClient();
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const perms = new Set(activeMembership?.permissions ?? []);

  const [contractEditor, setContractEditor] = useState<
    ContractResponse | 'new' | null
  >(null);
  const [editing, setEditing] = useState(false);
  const [documentSearch, setDocumentSearch] = useState('');
  const [activeTab, setActiveTab] = useState<ProfileTab>('overview');
  const [docCategoryFilter, setDocCategoryFilter] = useState('');
  const [uploadError, setUploadError] = useState<string | null>(null);

  const { data: employee, isLoading } = useQuery({
    queryKey: ['employee', id],
    queryFn: () => getEmployee(id),
    enabled: Boolean(id),
  });

  const { data: employment } = useQuery({
    queryKey: ['employee-employment', id],
    queryFn: () => getEmploymentDetails(id),
    enabled: Boolean(id && activeTab === 'employment'),
    retry: false,
  });

  const { data: contracts } = useQuery({
    queryKey: ['employee-contracts', id],
    queryFn: () => listEmployeeContracts(id),
    enabled: Boolean(
      id && activeTab === 'contracts' && perms.has('contract.read')
    ),
  });

  const {
    data: documents,
    isLoading: docsLoading,
    isError: docsError,
    refetch: retryDocs,
  } = useQuery({
    queryKey: ['employee-documents', id, docCategoryFilter],
    queryFn: () => listEmployeeDocuments(id, docCategoryFilter || undefined),
    enabled: Boolean(
      id && activeTab === 'documents' && perms.has('document.read')
    ),
  });

  const { data: rtwRecords } = useQuery({
    queryKey: ['employee-rtw', id],
    queryFn: () => listRightToWork(id),
    enabled: Boolean(id && activeTab === 'rtw' && perms.has('compliance.read')),
  });

  const { data: visaRecords } = useQuery({
    queryKey: ['employee-visas', id],
    queryFn: () => listVisaRecords(id),
    enabled: Boolean(
      id && activeTab === 'visas' && perms.has('compliance.read')
    ),
  });

  const { data: empHistory } = useQuery({
    queryKey: ['employee-history', id],
    queryFn: () => listEmploymentHistory(id),
    enabled: Boolean(id && activeTab === 'history'),
  });

  const { data: compHistory } = useQuery({
    queryKey: ['employee-compliance-history', id],
    queryFn: () => listComplianceHistory(id),
    enabled: Boolean(
      id && activeTab === 'history' && perms.has('compliance.read')
    ),
  });

  const uploadDocMutation = useMutation({
    mutationFn: (formData: FormData) => uploadEmployeeDocument(id, formData),
    onSuccess: () => {
      setUploadError(null);
      void queryClient.invalidateQueries({
        queryKey: ['employee-documents', id],
      });
    },
    onError: (err: Error) => setUploadError(err.message),
  });

  const handleDownload = async (docId: string, filename: string) => {
    const blob = await downloadDocumentBlob(docId);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (isLoading) {
    return <Loader label="Loading employee profile…" />;
  }

  if (!employee) {
    return (
      <div className="space-y-2">
        <p className="text-sm text-rose-700">Employee profile not found.</p>
        <Link
          to="/employees"
          className="text-sm text-primary-700 hover:underline"
        >
          Back to directory
        </Link>
      </div>
    );
  }

  const matchingDocuments =
    documents?.filter((doc) =>
      [doc.title, doc.original_filename].some((value) =>
        value.toLowerCase().includes(documentSearch.trim().toLowerCase())
      )
    ) ?? [];
  const tabs: { id: ProfileTab; label: string; visible: boolean }[] = [
    { id: 'overview', label: 'Overview', visible: true },
    { id: 'employment', label: 'Employment', visible: true },
    {
      id: 'contracts',
      label: 'Contracts',
      visible: perms.has('contract.read'),
    },
    {
      id: 'documents',
      label: 'Documents',
      visible: perms.has('document.read'),
    },
    {
      id: 'rtw',
      label: 'Right to Work',
      visible: perms.has('compliance.read'),
    },
    {
      id: 'visas',
      label: 'Visa Records',
      visible: perms.has('compliance.read'),
    },
    { id: 'history', label: 'Activity / History', visible: true },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2.5">
            <span
              aria-hidden="true"
              className="grid size-12 shrink-0 place-items-center rounded-xl bg-primary-100 text-lg font-semibold text-primary-700"
            >
              {employee.first_name[0]}
              {employee.last_name[0]}
            </span>
            <h1 className="text-page-title font-semibold tracking-tight text-foreground">
              {employee.first_name} {employee.last_name}
            </h1>
            <Badge
              variant={employee.status === 'active' ? 'compliant' : 'neutral'}
            >
              {employee.status}
            </Badge>
          </div>
          <p className="mt-1 font-mono text-xs text-slate-500">
            {employee.employee_code} · {employee.email}
          </p>
        </div>
        {editing && (
          <EmployeeContactEditor
            employee={employee}
            onClose={() => setEditing(false)}
            onSaved={() => {
              setEditing(false);
              void queryClient.invalidateQueries({
                queryKey: ['employee', id],
              });
              void queryClient.invalidateQueries({ queryKey: ['employees'] });
            }}
          />
        )}
        {perms.has('employee.update') && (
          <Button variant="outline" onClick={() => setEditing(true)}>
            Edit employee
          </Button>
        )}
        <Link
          to="/employees"
          className="text-sm font-medium text-slate-600 hover:underline"
        >
          Back to directory
        </Link>
      </div>

      <div className="flex flex-wrap gap-1 border-b border-slate-200">
        {tabs
          .filter((t) => t.visible)
          .map((t) => (
            <button
              key={t.id}
              type="button"
              aria-pressed={activeTab === t.id}
              onClick={() => setActiveTab(t.id)}
              className={`border-b-2 px-3 py-2 text-sm font-medium transition-colors ${
                activeTab === t.id
                  ? 'border-primary-600 text-primary-700'
                  : 'border-transparent text-slate-600 hover:text-slate-900'
              }`}
            >
              {t.label}
            </button>
          ))}
      </div>

      {activeTab === 'overview' && (
        <div className="grid gap-4 md:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Personal &amp; Address</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <p>
                <span className="text-slate-500">Phone:</span>{' '}
                {employee.phone ?? 'Not provided'}
              </p>
              <p>
                <span className="text-slate-500">Address:</span>{' '}
                {employee.address_line_1}, {employee.city}, {employee.postcode}{' '}
                ({employee.country})
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Emergency Contact</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm">
              <p className="font-medium text-slate-900">
                {employee.emergency_contact_name} (
                {employee.emergency_contact_relationship})
              </p>
              <p>{employee.emergency_contact_phone}</p>
            </CardContent>
          </Card>
        </div>
      )}

      {activeTab === 'employment' && (
        <Card>
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <CardTitle>Employment Details</CardTitle>
            {perms.has('employee.update') && !employment && (
              <button
                type="button"
                onClick={() =>
                  void upsertEmploymentDetails(id, {
                    employment_type: 'full_time',
                    job_title: 'Staff Member',
                    start_date: new Date().toISOString().slice(0, 10),
                    change_summary: 'Initial employment record',
                  }).then(() =>
                    queryClient.invalidateQueries({
                      queryKey: ['employee-employment', id],
                    })
                  )
                }
                className="rounded-md bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700"
              >
                Initialize Employment
              </button>
            )}
          </CardHeader>
          <CardContent>
            {employment ? (
              <dl className="grid gap-3 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-xs text-slate-500">Job Title</dt>
                  <dd className="font-medium text-slate-900">
                    {employment.job_title}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-slate-500">Type</dt>
                  <dd className="font-medium text-slate-900">
                    {employment.employment_type}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-slate-500">Start Date</dt>
                  <dd className="font-medium text-slate-900">
                    {employment.start_date}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-slate-500">Pay</dt>
                  <dd className="font-medium text-slate-900">
                    {employment.salary_restricted
                      ? 'Restricted (requires salary permission)'
                      : employment.pay_amount
                        ? `£${employment.pay_amount} (${employment.pay_frequency})`
                        : 'Not recorded'}
                  </dd>
                </div>
              </dl>
            ) : (
              <p className="text-sm text-slate-500">
                No employment details recorded yet.
              </p>
            )}
          </CardContent>
        </Card>
      )}

      {contractEditor && (
        <ContractEditor
          employeeId={id}
          contract={contractEditor === 'new' ? undefined : contractEditor}
          onClose={() => setContractEditor(null)}
          onSaved={() => {
            setContractEditor(null);
            void queryClient.invalidateQueries({
              queryKey: ['employee-contracts', id],
            });
          }}
        />
      )}
      {activeTab === 'contracts' && (
        <Card>
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <CardTitle>Employment Contracts</CardTitle>
            {perms.has('contract.update') && (
              <button
                type="button"
                onClick={() => setContractEditor('new')}
                className="rounded-md bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700"
              >
                + Add Contract
              </button>
            )}
          </CardHeader>
          <CardContent>
            {!contracts || contracts.length === 0 ? (
              <p className="text-sm text-slate-500">No contracts recorded.</p>
            ) : (
              <ul className="divide-y divide-slate-100">
                {contracts.map((c) => (
                  <li
                    key={c.id}
                    className="flex items-center justify-between py-2.5 text-sm"
                  >
                    <div>
                      <details>
                        <summary className="cursor-pointer font-medium">
                          {c.title}
                        </summary>
                        <p>
                          {displayDate(c.start_date)} –{' '}
                          {c.end_date ? displayDate(c.end_date) : 'Ongoing'}
                        </p>
                        <ul>
                          {c.versions.map((version) => (
                            <li key={version.id}>
                              Version {version.version_number} ·{' '}
                              {displayDate(version.created_at)} {version.notes}
                            </li>
                          ))}
                        </ul>
                      </details>
                      <p className="text-xs text-slate-500">
                        {c.contract_reference} · v{c.current_version} ·{' '}
                        {c.contract_type}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge variant="neutral">{c.status}</Badge>
                      {perms.has('contract.update') && (
                        <Button
                          variant="outline"
                          onClick={() => setContractEditor(c)}
                        >
                          Edit
                        </Button>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === 'documents' && (
        <Card>
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <CardTitle>Employee Documents</CardTitle>
            <select
              aria-label="Filter documents by category"
              value={docCategoryFilter}
              onChange={(e) => setDocCategoryFilter(e.target.value)}
              className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs"
            >
              <option value="">All categories</option>
              <option value="employment_contract">Employment Contract</option>
              <option value="right_to_work_evidence">
                Right-to-Work Evidence
              </option>
              <option value="visa_immigration_evidence">
                Visa / Immigration
              </option>
              <option value="identification">Identification</option>
              <option value="training_certificate">Training Certificate</option>
            </select>
          </CardHeader>
          <CardContent className="space-y-4">
            <input
              type="search"
              aria-label="Search documents"
              placeholder="Search document titles or filenames"
              value={documentSearch}
              onChange={(event) => setDocumentSearch(event.target.value)}
              className="w-full rounded-md border px-3 text-sm"
            />
            {perms.has('document.upload') && (
              <form
                className="flex flex-wrap items-center gap-2 rounded-md border border-slate-200 bg-slate-50 p-3"
                onSubmit={(e) => {
                  e.preventDefault();
                  const fd = new FormData(e.currentTarget);
                  const form = e.currentTarget;
                  uploadDocMutation.mutate(fd, {
                    onSuccess: () => form.reset(),
                  });
                }}
              >
                <input
                  name="title"
                  required
                  placeholder="Document title"
                  className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                />
                <select
                  aria-label="Document category"
                  name="category"
                  defaultValue="other_hr_document"
                  className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                >
                  <option value="employment_contract">
                    Employment Contract
                  </option>
                  <option value="right_to_work_evidence">RTW Evidence</option>
                  <option value="visa_immigration_evidence">
                    Visa Evidence
                  </option>
                  <option value="training_certificate">
                    Training Certificate
                  </option>
                  <option value="other_hr_document">Other HR Document</option>
                </select>
                <input
                  aria-label="Document file"
                  name="file"
                  type="file"
                  required
                  className="text-xs"
                />
                <button
                  type="submit"
                  disabled={uploadDocMutation.isPending}
                  className="inline-flex items-center gap-1 rounded bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700"
                >
                  <Upload className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>
                    {uploadDocMutation.isPending ? 'Uploading...' : 'Upload'}
                  </span>
                </button>
              </form>
            )}
            {uploadError && (
              <p role="alert" className="text-xs text-rose-700">
                {uploadError}
              </p>
            )}

            <QueryFeedback
              label="documents"
              loading={docsLoading}
              failed={docsError}
              retry={() => void retryDocs()}
            >
              {matchingDocuments.length === 0 ? (
                <p className="text-sm text-slate-500">
                  {documentSearch
                    ? 'No matching documents.'
                    : 'No documents uploaded.'}
                </p>
              ) : (
                <ul className="divide-y divide-slate-100">
                  {matchingDocuments.map((doc) => (
                    <li
                      key={doc.id}
                      className="flex items-center justify-between py-2.5 text-sm"
                    >
                      <div>
                        <details>
                          <summary className="cursor-pointer font-medium text-slate-900">
                            {doc.title}
                          </summary>
                          <p className="my-2 text-xs">
                            {doc.category.replace(/_/g, ' ')} · {doc.status} ·
                            Uploaded {displayDate(doc.created_at)}
                          </p>
                          <ul className="space-y-1 text-xs">
                            {doc.versions.map((version) => (
                              <li key={version.id}>
                                Version {version.version_number} ·{' '}
                                {version.original_filename} ·{' '}
                                {displayDate(version.created_at)}
                              </li>
                            ))}
                          </ul>
                        </details>
                        <p className="text-xs text-slate-500">
                          {doc.original_filename} · v{doc.current_version}
                          {doc.expiry_date
                            ? ` · Expires ${doc.expiry_date}`
                            : ''}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() =>
                            void handleDownload(
                              doc.id,
                              doc.original_filename
                            ).catch(() =>
                              toast.error('Unable to download this document.')
                            )
                          }
                          className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                        >
                          <Download
                            className="h-3.5 w-3.5"
                            aria-hidden="true"
                          />
                          <span>Download</span>
                        </button>
                        {perms.has('document.archive') && (
                          <button
                            type="button"
                            onClick={() =>
                              void archiveDocument(doc.id)
                                .then(() =>
                                  queryClient.invalidateQueries({
                                    queryKey: ['employee-documents', id],
                                  })
                                )
                                .catch(() =>
                                  toast.error('Unable to archive document.')
                                )
                            }
                            className="rounded border border-slate-300 px-2.5 py-1 text-xs text-slate-600 hover:bg-slate-50"
                          >
                            Archive
                          </button>
                        )}
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </QueryFeedback>
          </CardContent>
        </Card>
      )}

      {activeTab === 'rtw' && (
        <Card>
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <CardTitle>Right-to-Work Records</CardTitle>
            {perms.has('compliance.update') && (
              <button
                type="button"
                onClick={() =>
                  void createRightToWork(id, {
                    check_date: new Date().toISOString().slice(0, 10),
                    check_method: 'manual_document_check',
                    outcome: 'recorded_satisfactory',
                  }).then(() =>
                    queryClient.invalidateQueries({
                      queryKey: ['employee-rtw', id],
                    })
                  )
                }
                className="rounded-md bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700"
              >
                + Record RTW Check
              </button>
            )}
          </CardHeader>
          <CardContent className="space-y-3">
            <p className="rounded border border-slate-200 bg-slate-50 p-2.5 text-xs text-slate-600">
              HR record-keeping only: Staffora does not perform Home Office
              verification or make legal determinations of work eligibility.
            </p>
            {!rtwRecords || rtwRecords.length === 0 ? (
              <p className="text-sm text-slate-500">
                No right-to-work records logged.
              </p>
            ) : (
              <ul className="divide-y divide-slate-100">
                {rtwRecords.map((r) => (
                  <li
                    key={r.id}
                    className="flex items-center justify-between py-2.5 text-sm"
                  >
                    <div>
                      <p className="font-medium text-slate-900">
                        {r.check_method.replace(/_/g, ' ')} —{' '}
                        {r.outcome.replace(/_/g, ' ')}
                      </p>
                      <p className="text-xs text-slate-500">
                        Checked {r.check_date}
                        {r.follow_up_date
                          ? ` · Follow-up ${r.follow_up_date}`
                          : ''}
                      </p>
                    </div>
                    <Badge variant="neutral">{r.review_status}</Badge>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === 'visas' && (
        <Card>
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <CardTitle>Visa &amp; Immigration Records</CardTitle>
            {perms.has('compliance.update') && (
              <button
                type="button"
                onClick={() =>
                  void createVisaRecord(id, {
                    permission_category: 'Work Visa',
                    visa_type: 'Skilled Worker',
                    expiry_date: new Date(Date.now() + 90 * 86400000)
                      .toISOString()
                      .slice(0, 10),
                  }).then(() =>
                    queryClient.invalidateQueries({
                      queryKey: ['employee-visas', id],
                    })
                  )
                }
                className="rounded-md bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700"
              >
                + Add Visa Record
              </button>
            )}
          </CardHeader>
          <CardContent>
            {!visaRecords || visaRecords.length === 0 ? (
              <p className="text-sm text-slate-500">
                No visa records recorded.
              </p>
            ) : (
              <ul className="divide-y divide-slate-100">
                {visaRecords.map((v) => (
                  <li
                    key={v.id}
                    className="flex items-center justify-between py-2.5 text-sm"
                  >
                    <div>
                      <p className="font-medium text-slate-900">
                        {v.visa_type}
                      </p>
                      <p className="text-xs text-slate-500">
                        {v.permission_category} · Expires {v.expiry_date}
                      </p>
                    </div>
                    <Badge
                      variant={
                        v.expiry_status === 'expired' ? 'critical' : 'neutral'
                      }
                    >
                      {v.expiry_status}
                    </Badge>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      )}

      {activeTab === 'history' && (
        <Card>
          <CardHeader>
            <CardTitle>Employment &amp; Compliance History</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <h3 className="text-xs font-semibold uppercase text-slate-500">
                Employment Changes
              </h3>
              {!empHistory || empHistory.length === 0 ? (
                <p className="mt-1 text-xs text-slate-500">
                  No employment history.
                </p>
              ) : (
                <ul className="mt-1 divide-y divide-slate-100 text-xs">
                  {empHistory.map((h) => (
                    <li key={h.id} className="py-2">
                      {h.change_summary} ·{' '}
                      {new Date(h.created_at).toLocaleString()}
                    </li>
                  ))}
                </ul>
              )}
            </div>
            {perms.has('compliance.read') && (
              <div>
                <h3 className="text-xs font-semibold uppercase text-slate-500">
                  Compliance Changes
                </h3>
                {!compHistory || compHistory.length === 0 ? (
                  <p className="mt-1 text-xs text-slate-500">
                    No compliance history.
                  </p>
                ) : (
                  <ul className="mt-1 divide-y divide-slate-100 text-xs">
                    {compHistory.map((h) => (
                      <li key={h.id} className="py-2">
                        {h.summary} · {new Date(h.created_at).toLocaleString()}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
