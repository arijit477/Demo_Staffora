import { Loader } from '@/components/ui/Loader';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2 } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { completeReminder, listReminders } from '@/services/hrApi';
import { useAuthStore } from '@/stores/authStore';

export function RemindersPage() {
  const queryClient = useQueryClient();
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const canManage = activeMembership?.permissions.includes('reminder.manage') ?? false;

  const [statusFilter, setStatusFilter] = useState('pending');
  const [overdueOnly, setOverdueOnly] = useState(false);

  const { data: reminders, isLoading } = useQuery({
    queryKey: ['reminders', statusFilter, overdueOnly],
    queryFn: () =>
      listReminders({
        status: statusFilter || undefined,
        overdue_only: overdueOnly,
      }),
  });

  const completeMutation = useMutation({
    mutationFn: (id: string) => completeReminder(id, 'Completed via Staffora dashboard'),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['reminders'] });
      void queryClient.invalidateQueries({ queryKey: ['hr-dashboard-metrics'] });
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-page-title font-semibold tracking-tight text-foreground">
            Compliance Reminders
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Track follow-ups for right-to-work, visa, contract, and document expiries.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <select
            aria-label="Filter reminders by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All</option>
            <option value="pending">Pending</option>
            <option value="in_progress">In Progress</option>
            <option value="completed">Completed</option>
            <option value="dismissed">Dismissed</option>
          </select>

          <label className="flex items-center gap-1.5 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={overdueOnly}
              onChange={(e) => setOverdueOnly(e.target.checked)}
            />
            Overdue only
          </label>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Reminder Queue</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <Loader label="Loading reminders…" />
          ) : !reminders || reminders.length === 0 ? (
            <p className="text-sm text-slate-500">No reminders match the selected filters.</p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {reminders.map((rem) => (
                <li
                  key={rem.id}
                  className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="font-medium text-slate-900">{rem.title}</p>
                      {rem.is_overdue && <Badge variant="critical">Overdue</Badge>}
                      <Badge variant={rem.status === 'completed' ? 'compliant' : 'neutral'}>
                        {rem.status}
                      </Badge>
                    </div>
                    <p className="text-xs text-slate-500">
                      {rem.employee_name ?? 'Employee'} · Due {rem.due_date} · Priority:{' '}
                      {rem.priority}
                    </p>
                  </div>

                  {canManage && rem.status !== 'completed' && (
                    <button
                      type="button"
                      disabled={completeMutation.isPending}
                      onClick={() => completeMutation.mutate(rem.id)}
                      className="inline-flex items-center gap-1.5 self-start rounded-md bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700 disabled:opacity-60"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Mark Complete</span>
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
