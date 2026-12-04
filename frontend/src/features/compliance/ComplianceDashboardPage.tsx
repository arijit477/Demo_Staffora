import { useState } from 'react';
import { displayDate } from '@/utils/ukDate';
import { Loader } from '@/components/ui/Loader';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { getComplianceOverview, getHrDashboardMetrics } from '@/services/hrApi';
import type { ComplianceOverviewItem } from '@/types/hr';

function BucketSection({
  title,
  items,
  variant,
}: {
  title: string;
  items: ComplianceOverviewItem[];
  variant: 'critical' | 'warning' | 'neutral';
}) {
  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <CardTitle>{title}</CardTitle>
        <Badge variant={variant}>{items.length}</Badge>
      </CardHeader>
      <CardContent>
        {items.length === 0 ? (
          <p className="text-xs text-slate-500">No items in this category.</p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {items.map((item) => (
              <li
                key={item.record_id}
                className="flex items-center justify-between py-2.5 text-xs"
              >
                <div>
                  <Link
                    to={`/employees/${item.employee_id}`}
                    className="font-medium text-primary-700 hover:underline"
                  >
                    {item.employee_name} ({item.employee_code})
                  </Link>
                  <p className="text-slate-600">{item.title}</p>
                </div>
                <span className="tabular-nums text-slate-500">
                  {item.due_date ? displayDate(item.due_date) : 'No date'}
                </span>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}

export function ComplianceDashboardPage() {
  const [search, setSearch] = useState('');
  const filter = (items: ComplianceOverviewItem[]) =>
    items.filter((item) =>
      [
        item.title,
        item.employee_name,
        item.employee_code,
        item.record_type,
      ].some((value) =>
        value.toLowerCase().includes(search.trim().toLowerCase())
      )
    );
  const { data: metrics, isLoading: metricsLoading } = useQuery({
    queryKey: ['hr-dashboard-metrics'],
    queryFn: getHrDashboardMetrics,
  });
  const { data: overview, isLoading: overviewLoading } = useQuery({
    queryKey: ['compliance-overview'],
    queryFn: getComplianceOverview,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-page-title font-semibold tracking-tight text-foreground">
          HR Compliance Dashboard
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Operational record-keeping overview. Stored records do not replace
          statutory Home Office verification.
        </p>
      </div>

      {metricsLoading ? (
        <Loader label="Loading compliance metrics…" />
      ) : (
        metrics && (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Card>
              <CardContent className="pt-5">
                <p className="text-xs text-slate-500">
                  Active / Total Employees
                </p>
                <p className="mt-1 text-2xl font-semibold tabular-nums text-slate-900">
                  {metrics.active_employees} / {metrics.total_employees}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-5">
                <p className="text-xs text-slate-500">
                  Expired Compliance Records
                </p>
                <p className="mt-1 text-2xl font-semibold tabular-nums text-rose-700">
                  {metrics.expired_compliance_records}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-5">
                <p className="text-xs text-slate-500">
                  Visas / Contracts Expiring (30d)
                </p>
                <p className="mt-1 text-2xl font-semibold tabular-nums text-amber-700">
                  {metrics.visas_expiring_soon +
                    metrics.contracts_expiring_soon}
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-5">
                <p className="text-xs text-slate-500">
                  Overdue / Pending Reminders
                </p>
                <p className="mt-1 text-2xl font-semibold tabular-nums text-slate-900">
                  {metrics.overdue_reminders} / {metrics.pending_reminders}
                </p>
              </CardContent>
            </Card>
          </div>
        )
      )}

      <label className="block text-sm font-medium">
        Find compliance records
        <input
          type="search"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Employee, record or reference"
          className="mt-1 block w-full rounded-md border px-3 sm:max-w-md"
        />
      </label>
      {overviewLoading ? (
        <Loader label="Loading categorized items…" />
      ) : (
        overview && (
          <div className="grid gap-4 md:grid-cols-2">
            <BucketSection
              title="Urgent (Expired / Overdue)"
              items={filter(overview.urgent)}
              variant="critical"
            />
            <BucketSection
              title="Upcoming (Due within 7 days)"
              items={filter(overview.upcoming)}
              variant="warning"
            />
            <BucketSection
              title="Attention Required (Due within 30 days)"
              items={filter(overview.attention_required)}
              variant="warning"
            />
            <BucketSection
              title="Planned (Due within 90 days)"
              items={filter(overview.planned)}
              variant="neutral"
            />
          </div>
        )
      )}
    </div>
  );
}
