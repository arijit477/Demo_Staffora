import { toast } from 'sonner';
import { useAuthStore } from '@/stores/authStore';
import { Loader } from '@/components/ui/Loader';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Bell, CheckCheck } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import {
  listNotifications,
  markAllNotificationsRead,
  markNotificationRead,
} from '@/services/notificationsApi';

function getEntityRoute(
  entityType: string | null,
  permissions: string[]
): string | null {
  if (entityType === 'shift') return '/schedule';
  if (entityType === 'leave_request') return '/leave';
  if (
    entityType === 'compliance_reminder' &&
    permissions.includes('reminder.read')
  )
    return '/reminders';
  if (
    entityType === 'business_subscription' &&
    permissions.includes('billing.read')
  )
    return '/billing';
  return null;
}

export function NotificationsPage() {
  const membership = useAuthStore((state) => state.getActiveMembership());
  const queryClient = useQueryClient();
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [page, setPage] = useState(1);

  const { data, isLoading, isError } = useQuery({
    queryKey: ['notifications', page, unreadOnly],
    queryFn: () =>
      listNotifications({ page, page_size: 20, unread_only: unreadOnly }),
  });

  const markOneMutation = useMutation({
    mutationFn: (id: string) => markNotificationRead(id),
    onError: () => toast.error('Unable to mark notification as read.'),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['notifications'] });
      void queryClient.invalidateQueries({
        queryKey: ['notifications-unread-count'],
      });
    },
  });

  const markAllMutation = useMutation({
    mutationFn: () => markAllNotificationsRead(),
    onError: () => toast.error('Unable to update notifications.'),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['notifications'] });
      void queryClient.invalidateQueries({
        queryKey: ['notifications-unread-count'],
      });
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-page-title font-semibold tracking-tight text-foreground">
            Notifications
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Tenant-scoped operational, compliance, and billing alerts.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            aria-pressed={unreadOnly}
            onClick={() => {
              setPage(1);
              setUnreadOnly((v) => !v);
            }}
            className="rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            {unreadOnly ? 'Show All' : 'Unread Only'}
          </button>
          <button
            type="button"
            disabled={markAllMutation.isPending}
            onClick={() => markAllMutation.mutate()}
            className="inline-flex items-center gap-1.5 rounded bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700"
          >
            <CheckCheck className="h-3.5 w-3.5" />
            <span>Mark All Read</span>
          </button>
          <Link
            to="/notification-preferences"
            className="rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Preferences
          </Link>
        </div>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0">
          <CardTitle className="flex items-center gap-2">
            <Bell className="h-4 w-4 text-primary-700" />
            <span>Notification Centre</span>
          </CardTitle>
          {data && <Badge variant="neutral">{data.unread_count} unread</Badge>}
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <Loader label="Loading notifications…" />
          ) : isError ? (
            <p role="alert" className="text-sm text-rose-700">
              Unable to load notifications.
            </p>
          ) : !data || data.items.length === 0 ? (
            <p className="text-sm text-slate-500">
              No notifications to display.
            </p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {data.items.map((n) => {
                const targetRoute = getEntityRoute(
                  n.related_entity_type,
                  membership?.permissions ?? []
                );
                return (
                  <li
                    key={n.id}
                    className={`flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between ${
                      n.is_read
                        ? ''
                        : 'border-l-2 border-primary-500 bg-primary-50/50 pl-3'
                    }`}
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <p className="text-sm font-medium text-slate-900">
                          {n.title}
                        </p>
                        {!n.is_read && <Badge variant="warning">New</Badge>}
                      </div>
                      <p className="text-xs text-slate-600">{n.message}</p>
                      <p className="mt-0.5 text-xs text-slate-600">
                        {n.category} ·{' '}
                        {new Date(n.created_at).toLocaleString('en-GB', {
                          timeZone: 'Europe/London',
                          dateStyle: 'medium',
                          timeStyle: 'short',
                        })}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      {targetRoute && (
                        <Link
                          to={targetRoute}
                          className="rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                        >
                          Open
                        </Link>
                      )}
                      {!n.is_read && (
                        <button
                          type="button"
                          onClick={() => markOneMutation.mutate(n.id)}
                          className="rounded bg-slate-900 px-2.5 py-1 text-xs font-medium text-white hover:bg-slate-800"
                        >
                          Mark Read
                        </button>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}

          {data && data.total > data.page_size && (
            <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-xs">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="rounded border border-slate-300 px-2.5 py-1 disabled:opacity-40"
              >
                Previous
              </button>
              <span className="text-slate-500">Page {page}</span>
              <button
                type="button"
                disabled={page * data.page_size >= data.total}
                onClick={() => setPage((p) => p + 1)}
                className="rounded border border-slate-300 px-2.5 py-1 disabled:opacity-40"
              >
                Next
              </button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
