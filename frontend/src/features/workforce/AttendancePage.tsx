import { QueryFeedback } from '@/components/ui/QueryFeedback';
import { WorkforceTimeEditor } from './WorkforceTimeEditor';
import type { AttendanceSessionResponse } from '@/types/workforce';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Coffee, LogIn, LogOut } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { ApiClientError } from '@/services/apiClient';
import {
  clockIn,
  clockOut,
  endBreak,
  getAttendanceDashboard,
  getMyAttendance,
  listTeamAttendance,
  startBreak,
} from '@/services/workforceApi';
import { useAuthStore } from '@/stores/authStore';

export function AttendancePage() {
  const queryClient = useQueryClient();
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const perms = new Set(activeMembership?.permissions ?? []);
  const [editing, setEditing] = useState<AttendanceSessionResponse | null>(
    null
  );
  const [actionError, setActionError] = useState<string | null>(null);

  const { data: myHistory, ...myQuery } = useQuery({
    queryKey: ['my-attendance'],
    queryFn: getMyAttendance,
  });

  const { data: teamAttendance, ...teamQuery } = useQuery({
    queryKey: ['team-attendance'],
    queryFn: listTeamAttendance,
    enabled: perms.has('attendance.read'),
  });

  const { data: dashboard } = useQuery({
    queryKey: ['attendance-dashboard'],
    queryFn: getAttendanceDashboard,
    enabled: perms.has('attendance.read'),
  });

  const refreshAll = () => {
    setActionError(null);
    void queryClient.invalidateQueries({ queryKey: ['my-attendance'] });
    void queryClient.invalidateQueries({ queryKey: ['team-attendance'] });
    void queryClient.invalidateQueries({ queryKey: ['attendance-dashboard'] });
  };

  const clockInMut = useMutation({
    mutationFn: () => clockIn(),
    onSuccess: refreshAll,
    onError: (e: Error) =>
      setActionError(
        e instanceof ApiClientError ? e.message : 'Clock-in failed.'
      ),
  });
  const clockOutMut = useMutation({
    mutationFn: () => clockOut(),
    onSuccess: refreshAll,
    onError: (e: Error) =>
      setActionError(
        e instanceof ApiClientError ? e.message : 'Clock-out failed.'
      ),
  });
  const breakStartMut = useMutation({
    mutationFn: () => startBreak(),
    onSuccess: refreshAll,
    onError: (e: Error) =>
      setActionError(
        e instanceof ApiClientError ? e.message : 'Break start failed.'
      ),
  });
  const breakEndMut = useMutation({
    mutationFn: () => endBreak(),
    onSuccess: refreshAll,
    onError: (e: Error) =>
      setActionError(
        e instanceof ApiClientError ? e.message : 'Break end failed.'
      ),
  });

  const historyQuery = perms.has('attendance.read') ? teamQuery : myQuery;
  const activeSession = myHistory?.find((s) => s.clock_out_at === null);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-page-title font-semibold tracking-tight text-foreground">
          Attendance
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Review today's attendance and record your working time.
        </p>
      </div>

      {perms.has('attendance.clock') && (
        <Card>
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <CardTitle>Personal Clock Controls</CardTitle>
            {activeSession ? (
              <Badge variant="compliant">{activeSession.status}</Badge>
            ) : (
              <Badge variant="neutral">Not Clocked In</Badge>
            )}
          </CardHeader>
          <CardContent className="space-y-3">
            {actionError && (
              <p role="alert" className="text-xs text-rose-700">
                {actionError}
              </p>
            )}
            <div className="flex flex-wrap gap-2">
              {!activeSession ? (
                <button
                  type="button"
                  onClick={() => clockInMut.mutate()}
                  disabled={clockInMut.isPending}
                  className="inline-flex items-center gap-1.5 rounded bg-primary-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-primary-700"
                >
                  <LogIn className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Clock In</span>
                </button>
              ) : (
                <>
                  {activeSession.status !== 'on_break' ? (
                    <button
                      type="button"
                      onClick={() => breakStartMut.mutate()}
                      className="inline-flex items-center gap-1.5 rounded border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    >
                      <Coffee className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Start Break</span>
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={() => breakEndMut.mutate()}
                      className="inline-flex items-center gap-1.5 rounded bg-amber-600 px-3 py-2 text-xs font-medium text-white hover:bg-amber-700"
                    >
                      <Coffee className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>End Break</span>
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => clockOutMut.mutate()}
                    className="inline-flex items-center gap-1.5 rounded bg-navy px-3.5 py-2 text-xs font-medium text-white hover:bg-navy-700"
                  >
                    <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Clock Out</span>
                  </button>
                </>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {editing && (
        <WorkforceTimeEditor
          session={editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            refreshAll();
          }}
        />
      )}
      {dashboard && (
        <dl className="grid grid-cols-2 divide-x divide-y overflow-hidden rounded-xl border bg-white sm:grid-cols-3 xl:grid-cols-6">
          {[
            ['Scheduled', dashboard.scheduled_today],
            ['Clocked in', dashboard.clocked_in],
            ['On break', dashboard.on_break],
            ['Late arrivals', dashboard.late_arrivals],
            ['Completed', dashboard.completed_shifts],
            ['Pending review', dashboard.pending_review],
          ].map(([label, value]) => (
            <div key={label} className="p-4">
              <dt className="text-xs font-medium text-muted-foreground">
                {label}
              </dt>
              <dd className="mt-2 text-2xl font-semibold tabular-nums">
                {value}
              </dd>
            </div>
          ))}
        </dl>
      )}

      <Card>
        <CardHeader>
          <CardTitle>
            {perms.has('attendance.read')
              ? 'Team Attendance History'
              : 'My Attendance History'}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <QueryFeedback
            label="attendance records"
            loading={historyQuery.isLoading}
            failed={historyQuery.isError}
            retry={() => void historyQuery.refetch()}
          >
            {(() => {
              const rows = perms.has('attendance.read')
                ? teamAttendance
                : myHistory;
              if (!rows || rows.length === 0) {
                return (
                  <p className="text-sm text-slate-500">
                    No attendance records found.
                  </p>
                );
              }
              return (
                <ul className="divide-y divide-slate-100">
                  {rows.map((s) => (
                    <li
                      key={s.id}
                      className="flex items-center justify-between py-2.5 text-sm"
                    >
                      <div>
                        <p className="font-medium text-slate-900">
                          {s.employee_name ?? 'Employee'}
                        </p>
                        <p className="text-xs tabular-nums text-slate-500">
                          In:{' '}
                          {new Date(s.clock_in_at).toLocaleString('en-GB', {
                            timeZone: 'Europe/London',
                            dateStyle: 'short',
                            timeStyle: 'short',
                          })}
                          {s.clock_out_at
                            ? ` · Out: ${new Date(s.clock_out_at).toLocaleString('en-GB', { timeZone: 'Europe/London', dateStyle: 'short', timeStyle: 'short' })}`
                            : ''}
                        </p>
                      </div>
                      {perms.has('attendance.correct') && (
                        <button
                          className="rounded border px-2 py-1 text-xs"
                          onClick={() => setEditing(s)}
                        >
                          Correct times
                        </button>
                      )}
                      <details className="ml-2 text-xs">
                        <summary className="cursor-pointer text-primary-700">
                          Session details
                        </summary>
                        <p className="mt-2">
                          {s.breaks.length} breaks · {s.corrections.length}{' '}
                          corrections
                        </p>
                        {s.corrections.map((entry) => (
                          <p key={entry.id}>
                            {entry.field_name}: {entry.reason}
                          </p>
                        ))}
                      </details>
                      <Badge
                        variant={s.status === 'late' ? 'warning' : 'neutral'}
                      >
                        {s.status}
                      </Badge>
                    </li>
                  ))}
                </ul>
              );
            })()}
          </QueryFeedback>
        </CardContent>
      </Card>
    </div>
  );
}
