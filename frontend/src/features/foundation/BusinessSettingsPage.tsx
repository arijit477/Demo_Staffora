import { Loader } from '@/components/ui/Loader';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { getBusinessDetails } from '@/services/businessApi';
import { useAuthStore } from '@/stores/authStore';

export function BusinessSettingsPage() {
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const pages = [
    {
      label: 'Team and permissions',
      to: '/team',
      permission: 'membership.read',
    },
    { label: 'Workforce settings', to: '/workforce-settings', permission: '' },
    {
      label: 'Notification preferences',
      to: '/notification-preferences',
      permission: 'notification.read',
    },
    {
      label: 'Billing and subscription',
      to: '/billing',
      permission: 'billing.read',
    },
    { label: 'Account and sessions', to: '/account', permission: '' },
  ].filter(
    (item) =>
      !item.permission ||
      activeMembership?.permissions.includes(item.permission)
  );
  const businessId = activeMembership?.business_id;

  const { data: business, isLoading } = useQuery({
    queryKey: ['business-details', businessId],
    queryFn: () => getBusinessDetails(businessId!),
    enabled: Boolean(businessId),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-page-title font-semibold tracking-tight text-foreground">
            Business Settings
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Active tenant details verified by the backend.
          </p>
        </div>
        <Link
          to="/onboarding"
          className="rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          + New Business
        </Link>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{business?.name ?? 'Business Profile'}</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <Loader label="Loading business profile…" />
          ) : business ? (
            <dl className="grid gap-3 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-xs text-slate-500">Type</dt>
                <dd className="font-medium text-slate-900">
                  {business.business_type}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Email</dt>
                <dd className="font-medium text-slate-900">
                  {business.business_email}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Address</dt>
                <dd className="font-medium text-slate-900">
                  {business.address_line_1}, {business.postcode}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Country / Timezone</dt>
                <dd className="font-medium text-slate-900">
                  {business.country} · {business.timezone}
                </dd>
              </div>
            </dl>
          ) : (
            <p>Select or create a business to view settings.</p>
          )}
        </CardContent>
      </Card>
      <section>
        <h2 className="mb-3 text-lg font-semibold">Workspace settings</h2>
        <nav
          aria-label="Settings sections"
          className="grid gap-2 sm:grid-cols-2"
        >
          {pages.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              className="rounded-lg border bg-white px-4 py-3 text-sm font-medium text-primary-700 hover:bg-primary-50"
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </section>
    </div>
  );
}
