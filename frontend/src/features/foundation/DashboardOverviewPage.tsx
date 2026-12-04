import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  ArrowUpRight,
  CalendarDays,
  Clock,
  Bell,
  ShieldCheck,
  Users,
} from 'lucide-react';
import { Loader } from '@/components/ui/Loader';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { getHrDashboardMetrics } from '@/services/hrApi';
import { getUnreadCount } from '@/services/notificationsApi';
import {
  getAttendanceDashboard,
  getLeaveOverview,
} from '@/services/workforceApi';
import { useAuthStore } from '@/stores/authStore';

export function DashboardOverviewPage() {
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const perms = new Set(activeMembership?.permissions ?? []);

  const hrMetricsQuery = useQuery({
    queryKey: ['overview-hr-metrics', activeMembership?.business_id],
    queryFn: getHrDashboardMetrics,
    enabled: Boolean(activeMembership && perms.has('compliance.read')),
  });

  const attendanceQuery = useQuery({
    queryKey: ['overview-attendance', activeMembership?.business_id],
    queryFn: getAttendanceDashboard,
    enabled: Boolean(activeMembership && perms.has('attendance.read')),
  });

  const leaveOverviewQuery = useQuery({
    queryKey: ['overview-leave', activeMembership?.business_id],
    queryFn: getLeaveOverview,
    enabled: Boolean(activeMembership && perms.has('leave.read')),
  });

  const unreadQuery = useQuery({
    queryKey: ['notifications-unread-count', activeMembership?.business_id],
    queryFn: getUnreadCount,
    enabled: Boolean(activeMembership && perms.has('notification.read')),
  });

  const { data: hr } = hrMetricsQuery;
  const { data: attendance } = attendanceQuery;
  const { data: leave } = leaveOverviewQuery;
  const { data: unread } = unreadQuery;
  const queries = [
    hrMetricsQuery,
    attendanceQuery,
    leaveOverviewQuery,
    unreadQuery,
  ];
  const metrics = [
    ...(hr
      ? [
          {
            label: 'Employees',
            value: hr.total_employees,
            detail: `${hr.active_employees} active`,
            to: perms.has('employee.read') ? '/employees' : '/compliance',
            icon: Users,
          },
        ]
      : []),
    ...(attendance
      ? [
          {
            label: 'Clocked in',
            value: attendance.clocked_in,
            detail: `${attendance.scheduled_today} scheduled today`,
            to: '/attendance',
            icon: Clock,
          },
        ]
      : []),
    ...(leave
      ? [
          {
            label: 'Leave requests',
            value: leave.pending_requests,
            detail: 'Pending review',
            to: '/leave',
            icon: CalendarDays,
          },
        ]
      : []),
    ...(unread
      ? [
          {
            label: 'Notifications',
            value: unread.unread_count,
            detail: 'Unread messages',
            to: '/notifications',
            icon: Bell,
          },
        ]
      : []),
  ];
  const queue = [
    ...(hr
      ? [
          {
            label: 'Expired compliance records',
            count: hr.expired_compliance_records,
            to: '/compliance',
          },
          {
            label: 'Documents requiring review',
            count: hr.documents_requiring_review,
            to: '/compliance',
          },
          {
            label: 'Visas expiring soon',
            count: hr.visas_expiring_soon,
            to: '/compliance',
          },
        ]
      : []),
    ...(attendance
      ? [
          {
            label: 'Attendance awaiting review',
            count: attendance.pending_review,
            to: '/attendance',
          },
        ]
      : []),
    ...(leave
      ? [
          {
            label: 'Pending leave requests',
            count: leave.pending_requests,
            to: '/leave',
          },
        ]
      : []),
  ].filter((item) => item.count > 0);
  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-page-title font-semibold tracking-tight">
            Business overview
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {activeMembership?.business_name ?? 'Your workspace'}
          </p>
        </div>
        <p className="text-sm text-muted-foreground">
          {new Intl.DateTimeFormat('en-GB', {
            dateStyle: 'full',
            timeZone: 'Europe/London',
          }).format(new Date())}
        </p>
      </header>
      {!activeMembership && (
        <Link className="text-primary-700 underline" to="/onboarding">
          Set up a business workspace
        </Link>
      )}
      {queries.some((query) => query.isLoading) && (
        <Loader label="Loading overview…" />
      )}
      {queries.some((query) => query.isError) && (
        <p
          role="alert"
          className="rounded-md bg-status-warning-surface p-3 text-sm"
        >
          Some figures are unavailable.{' '}
          <button
            className="underline"
            onClick={() =>
              queries
                .filter((query) => query.isError)
                .forEach((query) => void query.refetch())
            }
          >
            Try again
          </button>
        </p>
      )}
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {metrics.map((metric) => (
          <Link
            key={metric.label}
            to={metric.to}
            className="rounded-xl border bg-white p-3 sm:p-5 hover:border-primary-400"
          >
            <div className="flex items-center justify-between text-sm font-medium text-muted-foreground">
              {metric.label}
              <metric.icon size={17} />
            </div>
            <p className="my-2 text-3xl font-semibold tabular-nums">
              {metric.value}
            </p>
            <p className="text-xs text-muted-foreground">{metric.detail}</p>
          </Link>
        ))}
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        {(hr || attendance || leave) && (
          <Card>
            <CardHeader>
              <CardTitle>Requires attention</CardTitle>
            </CardHeader>
            <CardContent>
              {queue.length ? (
                <ul className="divide-y">
                  {queue.map((item) => (
                    <li key={item.label}>
                      <Link
                        to={item.to}
                        className="flex items-center gap-3 py-3 hover:text-primary-700"
                      >
                        <span className="grid min-w-8 place-items-center rounded bg-status-warning-surface p-1 font-semibold tabular-nums text-status-warning">
                          {item.count}
                        </span>
                        {item.label}
                        <ArrowUpRight className="ml-auto" size={16} />
                      </Link>
                    </li>
                  ))}
                </ul>
              ) : (
                'No outstanding items in the available summaries.'
              )}
            </CardContent>
          </Card>
        )}
        {hr && (
          <Card>
            <CardHeader>
              <CardTitle>Workforce distribution</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {[
                ['Active', hr.active_employees],
                ['On leave', hr.on_leave_employees],
                ['Draft', hr.draft_employees],
              ].map(([label, value]) => (
                <div key={label}>
                  <div className="flex justify-between">
                    <span>{label}</span>
                    <strong className="tabular-nums">{value}</strong>
                  </div>
                  <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-primary-600"
                      style={{
                        width: `${(Number(value) / Math.max(1, hr.total_employees)) * 100}%`,
                      }}
                    />
                  </div>
                </div>
              ))}
              <p className="text-xs">Share of {hr.total_employees} employees</p>
            </CardContent>
          </Card>
        )}
      </div>
      {activeMembership && (
        <section>
          <h2 className="mb-3 text-lg font-semibold">Workspace shortcuts</h2>
          <div className="flex flex-wrap gap-2">
            {[
              { to: '/schedule', label: 'Weekly schedule', icon: CalendarDays },
              { to: '/attendance', label: 'Attendance', icon: Clock },
              { to: '/leave', label: 'Leave management', icon: ShieldCheck },
            ].map((item) => (
              <Link
                key={item.to}
                to={item.to}
                className="inline-flex items-center gap-2 rounded-md border bg-white px-3 py-2 text-sm hover:bg-primary-50"
              >
                <item.icon size={16} />
                {item.label}
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
