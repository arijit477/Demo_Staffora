import { useQuery } from '@tanstack/react-query';
import { Card, CardContent } from '@/components/ui/Card';
import { getAttendanceDashboard, getLeaveOverview } from '@/services/workforceApi';
import { useAuthStore } from '@/stores/authStore';

export function WorkforceOverviewPage() {
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const perms = new Set(activeMembership?.permissions ?? []);

  const { data: att } = useQuery({
    queryKey: ['attendance-dashboard'],
    queryFn: getAttendanceDashboard,
    enabled: perms.has('attendance.read'),
  });

  const { data: leave } = useQuery({
    queryKey: ['leave-overview'],
    queryFn: getLeaveOverview,
    enabled: perms.has('leave.read'),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-page-title font-semibold tracking-tight text-foreground">
          Workforce Overview
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Live operational snapshot for today&apos;s shifts, attendance, and leave.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {att && (
          <>
            <Card>
              <CardContent className="pt-5">
                <p className="text-xs text-slate-500">Scheduled Today</p>
                <p className="mt-1 text-2xl font-semibold tabular-nums">{att.scheduled_today}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-5">
                <p className="text-xs text-slate-500">Clocked In / On Break</p>
                <p className="mt-1 text-2xl font-semibold tabular-nums text-emerald-700">
                  {att.clocked_in} / {att.on_break}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-5">
                <p className="text-xs text-slate-500">Late / Missing Clock-Ins</p>
                <p className="mt-1 text-2xl font-semibold tabular-nums text-amber-700">
                  {att.late_arrivals} / {att.missing_clock_ins}
                </p>
              </CardContent>
            </Card>
          </>
        )}

        {leave && (
          <>
            <Card>
              <CardContent className="pt-5">
                <p className="text-xs text-slate-500">Pending Leave Requests</p>
                <p className="mt-1 text-2xl font-semibold tabular-nums text-amber-700">
                  {leave.pending_requests}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-5">
                <p className="text-xs text-slate-500">Approved Leave Today</p>
                <p className="mt-1 text-2xl font-semibold tabular-nums">{leave.approved_today}</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-5">
                <p className="text-xs text-slate-500">Upcoming Approved Leave</p>
                <p className="mt-1 text-2xl font-semibold tabular-nums">
                  {leave.upcoming_approved}
                </p>
              </CardContent>
            </Card>
          </>
        )}
      </div>
    </div>
  );
}
