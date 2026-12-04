import { Skeleton } from '@/components/ui/Skeleton';
import { useQuery } from '@tanstack/react-query';
import { Plus, Search, Users } from 'lucide-react';
import {
  getCoreRowModel,
  useReactTable,
  type VisibilityState,
} from '@tanstack/react-table';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent } from '@/components/ui/Card';
import { listEmployees } from '@/services/hrApi';
import { useAuthStore } from '@/stores/authStore';
import type { EmployeeResponse, EmployeeStatus } from '@/types/hr';

const noEmployees: EmployeeResponse[] = [];

function statusVariant(status: EmployeeStatus) {
  if (status === 'active') return 'compliant' as const;
  if (status === 'on_leave' || status === 'draft') return 'warning' as const;
  if (status === 'suspended' || status === 'terminated')
    return 'critical' as const;
  return 'neutral' as const;
}

export function EmployeeDirectoryPage() {
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const canCreate =
    activeMembership?.permissions.includes('employee.update') ?? false;

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [page, setPage] = useState(1);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['employees', search, statusFilter, page],
    queryFn: () =>
      listEmployees({
        search,
        status: statusFilter || undefined,
        page,
        page_size: 15,
      }),
  });

  const [visibility, setVisibility] = useState<VisibilityState>({});
  const table = useReactTable({
    data: data?.items ?? noEmployees,
    columns: [
      { accessorKey: 'employee_code', header: 'Employee ID' },
      { accessorKey: 'job_title', header: 'Role / department' },
    ],
    state: { columnVisibility: visibility },
    onColumnVisibilityChange: setVisibility,
    getCoreRowModel: getCoreRowModel(),
    getRowId: (employee) => employee.id,
  });
  const showId = table.getColumn('employee_code')?.getIsVisible();
  const showRole = table.getColumn('job_title')?.getIsVisible();
  const totalPages = data
    ? Math.max(1, Math.ceil(data.total / data.page_size))
    : 1;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-page-title font-semibold tracking-tight text-foreground">
            Employees
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            {data
              ? `${data.total} matching employee${data.total === 1 ? '' : 's'}`
              : 'Employee directory'}
          </p>
        </div>
        {canCreate && (
          <Link
            to="/employees/new"
            className="inline-flex items-center gap-2 self-start rounded-md bg-primary-600 px-3.5 py-2 text-sm font-medium text-white shadow-sm hover:bg-primary-700"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            <span>Add Employee</span>
          </Link>
        )}
      </div>

      <Card>
        <CardContent className="pt-5">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="relative flex-1">
              <Search
                className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400"
                aria-hidden="true"
              />
              <input
                type="search"
                aria-label="Search employees"
                placeholder="Search by name, employee ID, or email..."
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
                className="w-full rounded-md border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-primary-600 focus:outline-none focus:ring-2 focus:ring-primary-600/30"
              />
            </div>

            <details className="relative hidden lg:block">
              <summary className="cursor-pointer rounded-md border px-3 py-2 text-sm">
                Columns
              </summary>
              <div className="absolute z-10 mt-1 w-44 rounded-md border bg-white p-3 shadow-md">
                {table.getAllLeafColumns().map((column) => (
                  <label
                    key={column.id}
                    className="flex items-center gap-2 py-1 text-sm"
                  >
                    <input
                      type="checkbox"
                      checked={column.getIsVisible()}
                      onChange={column.getToggleVisibilityHandler()}
                    />
                    {String(column.columnDef.header)}
                  </label>
                ))}
              </div>
            </details>
            <select
              aria-label="Filter by status"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(1);
              }}
              className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm focus:border-primary-600 focus:outline-none focus:ring-2 focus:ring-primary-600/30"
            >
              <option value="">All statuses</option>
              <option value="draft">Draft</option>
              <option value="active">Active</option>
              <option value="on_leave">On Leave</option>
              <option value="suspended">Suspended</option>
              <option value="terminated">Terminated</option>
              <option value="archived">Archived</option>
            </select>
          </div>
        </CardContent>
      </Card>

      {isLoading ? (
        <Skeleton label="Loading employees…" />
      ) : error ? (
        <Card>
          <CardContent
            className="py-8 text-center text-sm text-rose-700"
            role="alert"
          >
            Unable to load employees.{' '}
            <button onClick={() => void refetch()} className="underline">
              Try again
            </button>
          </CardContent>
        </Card>
      ) : !data || data.items.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center py-12 text-center">
            <Users className="h-8 w-8 text-slate-400" aria-hidden="true" />
            <p className="mt-2 font-medium text-slate-900">
              No employees found
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Try adjusting your search or create a new employee profile.
            </p>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-medium uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Employee</th>
                  {showId && (
                    <th className="hidden px-4 py-3 lg:table-cell">ID</th>
                  )}
                  {showRole && (
                    <th className="hidden px-4 py-3 md:table-cell">
                      Role / Dept
                    </th>
                  )}
                  <th className="px-4 py-3">Status</th>
                  <th className="hidden px-4 py-3 text-right md:table-cell">
                    Action
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {table.getRowModel().rows.map(({ original: emp }) => (
                  <tr key={emp.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <Link
                        to={`/employees/${emp.id}`}
                        className="font-semibold text-primary-700 hover:underline"
                      >
                        {emp.first_name} {emp.last_name}
                      </Link>
                      <p className="text-xs text-slate-500">{emp.email}</p>
                    </td>
                    {showId && (
                      <td className="hidden px-4 py-3 lg:table-cell font-mono text-xs text-slate-600">
                        {emp.employee_code}
                      </td>
                    )}
                    {showRole && (
                      <td className="hidden px-4 py-3 text-xs text-slate-600 md:table-cell">
                        {emp.job_title ? (
                          <span>
                            {emp.job_title}
                            {emp.department ? ` · ${emp.department}` : ''}
                          </span>
                        ) : (
                          <span className="text-slate-400">Not set</span>
                        )}
                      </td>
                    )}
                    <td className="px-4 py-3">
                      <Badge variant={statusVariant(emp.status)}>
                        {emp.status.replace('_', ' ')}
                      </Badge>
                    </td>
                    <td className="hidden px-4 py-3 text-right md:table-cell">
                      <Link
                        to={`/employees/${emp.id}`}
                        className="font-medium text-primary-700 hover:underline"
                      >
                        View profile
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-xs text-slate-600">
            <span>
              Showing page {data.page} of {totalPages} ({data.total} total)
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="rounded border border-slate-300 px-2.5 py-1 hover:bg-slate-50 disabled:opacity-50"
              >
                Previous
              </button>
              <button
                type="button"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="rounded border border-slate-300 px-2.5 py-1 hover:bg-slate-50 disabled:opacity-50"
              >
                Next
              </button>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
