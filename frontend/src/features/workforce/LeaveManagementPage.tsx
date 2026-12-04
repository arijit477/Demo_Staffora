import { QueryFeedback } from '@/components/ui/QueryFeedback';
import { Modal } from '@/components/ui/Modal';
import { Button } from '@/components/ui/Button';
import { displayDate } from '@/utils/ukDate';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { ApiClientError } from '@/services/apiClient';
import {
  approveLeaveRequest,
  createLeaveRequest,
  listLeaveBalances,
  listLeaveRequests,
  listLeaveTypes,
  rejectLeaveRequest,
} from '@/services/workforceApi';
import { useAuthStore } from '@/stores/authStore';

export function LeaveManagementPage() {
  const queryClient = useQueryClient();
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const perms = new Set(activeMembership?.permissions ?? []);

  const [leaveTypeId, setLeaveTypeId] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [review, setReview] = useState<{
    id: string;
    action: 'approve' | 'reject';
    name: string;
  } | null>(null);
  const [statusFilter, setStatusFilter] = useState('');
  const [reason, setReason] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: leaveTypes } = useQuery({
    queryKey: ['leave-types'],
    queryFn: listLeaveTypes,
  });
  const {
    data: requests,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: ['leave-requests'],
    queryFn: listLeaveRequests,
  });
  const { data: balances } = useQuery({
    queryKey: ['leave-balances'],
    queryFn: listLeaveBalances,
    enabled: perms.has('leave.balance.read'),
  });

  const refreshLeave = () => {
    setErrorMsg(null);
    setReview(null);
    void queryClient.invalidateQueries({ queryKey: ['leave-requests'] });
    void queryClient.invalidateQueries({ queryKey: ['leave-balances'] });
    void queryClient.invalidateQueries({ queryKey: ['leave-overview'] });
  };

  const requestMutation = useMutation({
    mutationFn: () =>
      createLeaveRequest({
        leave_type_id: leaveTypeId || leaveTypes?.[0]?.id || '',
        start_date: startDate,
        end_date: endDate,
        reason: reason || undefined,
      }),
    onSuccess: () => {
      setStartDate('');
      setEndDate('');
      setReason('');
      refreshLeave();
    },
    onError: (e: Error) =>
      setErrorMsg(
        e instanceof ApiClientError
          ? e.message
          : 'Unable to submit leave request.'
      ),
  });

  const approveMutation = useMutation({
    mutationFn: (id: string) => approveLeaveRequest(id),
    onSuccess: refreshLeave,
    onError: (e: Error) =>
      setErrorMsg(
        e instanceof ApiClientError ? e.message : 'Unable to approve request.'
      ),
  });

  const rejectMutation = useMutation({
    mutationFn: (id: string) => rejectLeaveRequest(id),
    onSuccess: refreshLeave,
    onError: (e: Error) =>
      setErrorMsg(
        e instanceof ApiClientError ? e.message : 'Unable to reject request.'
      ),
  });

  const visibleRequests = requests?.filter(
    (request) => !statusFilter || request.status === statusFilter
  );
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-page-title font-semibold tracking-tight text-foreground">
          Leave Management
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Submit leave requests, track balances, and review team approvals.
        </p>
      </div>

      {review && (
        <Modal label="Review leave request" onClose={() => setReview(null)}>
          <div className="space-y-4 p-5">
            <h2 className="font-semibold">
              {review.action === 'approve' ? 'Approve' : 'Reject'} leave request
              for {review.name}?
            </h2>
            {errorMsg && (
              <p role="alert" className="text-status-critical">
                {errorMsg}
              </p>
            )}
            <div className="flex gap-2">
              <Button
                pending={approveMutation.isPending || rejectMutation.isPending}
                onClick={() =>
                  review.action === 'approve'
                    ? approveMutation.mutate(review.id)
                    : rejectMutation.mutate(review.id)
                }
              >
                Confirm {review.action === 'approve' ? 'approval' : 'rejection'}
              </Button>
              <Button variant="outline" onClick={() => setReview(null)}>
                Close
              </Button>
            </div>
          </div>
        </Modal>
      )}
      {errorMsg && !review && (
        <div
          role="alert"
          className="rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700"
        >
          {errorMsg}
        </div>
      )}

      {balances && balances.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {balances.map((b) => (
            <Card key={b.id}>
              <CardContent className="pt-4">
                <p className="text-xs font-medium text-slate-700">
                  {b.employee_name} · {b.leave_type_name} ({b.leave_year})
                </p>
                <p className="mt-1 text-xl font-semibold tabular-nums text-slate-900">
                  {b.remaining_amount} {b.unit} remaining
                </p>
                <p className="text-xs text-slate-500">
                  Used: {b.used_amount} · Pending: {b.pending_amount} ·
                  Entitled: {b.entitled_amount}
                </p>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {perms.has('leave.request') && leaveTypes && leaveTypes.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Request Leave</CardTitle>
          </CardHeader>
          <CardContent>
            <form
              className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3"
              onSubmit={(e) => {
                e.preventDefault();
                requestMutation.mutate();
              }}
            >
              <select
                aria-label="Leave type"
                value={leaveTypeId || leaveTypes[0]?.id}
                onChange={(e) => setLeaveTypeId(e.target.value)}
                className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
              >
                {leaveTypes.map((lt) => (
                  <option key={lt.id} value={lt.id}>
                    {lt.name}
                  </option>
                ))}
              </select>
              <input
                type="date"
                aria-label="Start date"
                required
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="rounded border border-slate-300 px-2.5 py-1.5 text-xs"
              />
              <input
                type="date"
                aria-label="End date"
                required
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="rounded border border-slate-300 px-2.5 py-1.5 text-xs"
              />
              <input
                placeholder="Reason (optional)"
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                className="rounded border border-slate-300 px-2.5 py-1.5 text-xs"
              />
              <button
                type="submit"
                disabled={requestMutation.isPending}
                className="rounded bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700"
              >
                {requestMutation.isPending ? 'Submitting...' : 'Submit Request'}
              </button>
            </form>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Leave Requests</CardTitle>
          <select
            aria-label="Filter leave requests by status"
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
            className="mt-2 w-fit rounded-md border px-3 text-sm"
          >
            <option value="">All statuses</option>
            {Array.from(
              new Set(requests?.map((request) => request.status))
            ).map((status) => (
              <option key={status}>{status}</option>
            ))}
          </select>
        </CardHeader>
        <CardContent>
          <QueryFeedback
            label="leave requests"
            loading={isLoading}
            failed={isError}
            retry={() => void refetch()}
          >
            {!visibleRequests || visibleRequests.length === 0 ? (
              <p className="text-sm text-slate-500">No leave requests found.</p>
            ) : (
              <ul className="divide-y divide-slate-100">
                {visibleRequests.map((req) => (
                  <li
                    key={req.id}
                    className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <p className="font-medium text-slate-900">
                          {req.employee_name} — {req.leave_type_name}
                        </p>
                        <Badge
                          variant={
                            req.status === 'approved'
                              ? 'compliant'
                              : req.status === 'rejected'
                                ? 'critical'
                                : 'warning'
                          }
                        >
                          {req.status}
                        </Badge>
                      </div>
                      <p className="text-xs tabular-nums text-slate-500">
                        {displayDate(req.start_date)} →{' '}
                        {displayDate(req.end_date)} ({req.total_days} days)
                      </p>
                    </div>

                    {perms.has('leave.approve') && req.status === 'pending' && (
                      <div className="flex gap-2">
                        <button
                          type="button"
                          disabled={
                            approveMutation.isPending ||
                            rejectMutation.isPending
                          }
                          onClick={() => {
                            setErrorMsg(null);
                            setReview({
                              id: req.id,
                              action: 'approve',
                              name: req.employee_name ?? 'employee',
                            });
                          }}
                          className="rounded bg-primary-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-primary-700"
                        >
                          Approve
                        </button>
                        <button
                          type="button"
                          disabled={
                            approveMutation.isPending ||
                            rejectMutation.isPending
                          }
                          onClick={() => {
                            setErrorMsg(null);
                            setReview({
                              id: req.id,
                              action: 'reject',
                              name: req.employee_name ?? 'employee',
                            });
                          }}
                          className="rounded border border-rose-300 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50"
                        >
                          Reject
                        </button>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </QueryFeedback>
        </CardContent>
      </Card>
    </div>
  );
}
