import { toast } from 'sonner';
import { WorkforceTimeEditor } from './WorkforceTimeEditor';
import type { ShiftResponse } from '@/types/workforce';
import {
  displayDate,
  londonDay,
  londonInstant,
  londonTime,
  shiftDay,
} from '@/utils/ukDate';
import { Loader } from '@/components/ui/Loader';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { listEmployees } from '@/services/hrApi';
import {
  cancelShift,
  createShift,
  getWeekSchedule,
  publishShift,
} from '@/services/workforceApi';
import { useAuthStore } from '@/stores/authStore';

function getMondayIso(offsetWeeks = 0): string {
  const today = londonDay(new Date());
  const weekday = new Date(today + 'T12:00:00Z').getUTCDay();
  return shiftDay(today, offsetWeeks * 7 - ((weekday + 6) % 7));
}

export function SchedulePage() {
  const queryClient = useQueryClient();
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const perms = new Set(activeMembership?.permissions ?? []);

  const [editing, setEditing] = useState<ShiftResponse | null>(null);
  const [repeatedHour, setRepeatedHour] = useState('');
  const [weekOffset, setWeekOffset] = useState(0);
  const weekStart = getMondayIso(weekOffset);
  const [empFilter, setEmpFilter] = useState('');
  const [roleLabel, setRoleLabel] = useState('');
  const [selectedEmpId, setSelectedEmpId] = useState('');
  const [shiftDate, setShiftDate] = useState(weekStart);
  const [startTime, setStartTime] = useState('09:00');
  const [endTime, setEndTime] = useState('17:00');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const {
    data: shifts,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: ['week-schedule', weekStart, empFilter],
    queryFn: () =>
      getWeekSchedule({
        week_start: weekStart,
        employee_id: empFilter || undefined,
      }),
  });

  const { data: employees } = useQuery({
    queryKey: ['employees-for-schedule'],
    queryFn: () => listEmployees({ page: 1, page_size: 100 }),
    enabled: perms.has('employee.read'),
  });

  const days = Array.from({ length: 7 }, (_, index) =>
    shiftDay(weekStart, index)
  );
  const employeesInWeek = new Map(
    shifts?.map((shift) => [
      shift.employee_id,
      shift.employee_name ?? 'Unassigned',
    ])
  );
  const createMutation = useMutation({
    mutationFn: async () =>
      createShift({
        employee_id: selectedEmpId || undefined,
        shift_type: 'regular',
        role_label: roleLabel || 'Staff',
        starts_at: londonInstant(
          `${shiftDate}T${startTime}`,
          undefined,
          repeatedHour
        ),
        ends_at: londonInstant(
          `${endTime < startTime ? shiftDay(shiftDate, 1) : shiftDate}T${endTime}`,
          undefined,
          repeatedHour
        ),
        break_minutes: 30,
        acknowledge_warnings: true,
      }),
    onSuccess: () => {
      setErrorMsg(null);
      setRoleLabel('');
      void queryClient.invalidateQueries({ queryKey: ['week-schedule'] });
    },
    onError: (err: Error) => {
      setErrorMsg(err.message || 'Unable to create shift.');
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-page-title font-semibold tracking-tight text-foreground">
            Weekly Schedule
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Week starting {displayDate(weekStart)}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            aria-label="Previous week"
            onClick={() => setWeekOffset((w) => w - 1)}
            className="rounded border border-slate-300 bg-white p-2 hover:bg-slate-50"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => setWeekOffset(0)}
            className="rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium hover:bg-slate-50"
          >
            This Week
          </button>
          <button
            type="button"
            aria-label="Next week"
            onClick={() => setWeekOffset((w) => w + 1)}
            className="rounded border border-slate-300 bg-white p-2 hover:bg-slate-50"
          >
            <ChevronRight className="h-4 w-4" />
          </button>
        </div>
      </div>

      {perms.has('schedule.create') && (
        <Card>
          <CardHeader>
            <CardTitle>Create Shift</CardTitle>
          </CardHeader>
          <CardContent>
            {errorMsg && (
              <p role="alert" className="mb-3 text-xs text-rose-700">
                {errorMsg}
              </p>
            )}
            <form
              className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3"
              onSubmit={(e) => {
                e.preventDefault();
                createMutation.mutate();
              }}
            >
              <input
                placeholder="Role (e.g. Chef)"
                required
                value={roleLabel}
                onChange={(e) => setRoleLabel(e.target.value)}
                className="rounded border border-slate-300 px-2.5 py-1.5 text-xs"
              />
              <select
                aria-label="Assign employee"
                value={selectedEmpId}
                onChange={(e) => setSelectedEmpId(e.target.value)}
                className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
              >
                <option value="">Unassigned</option>
                {employees?.items.map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.first_name} {e.last_name}
                  </option>
                ))}
              </select>
              <input
                aria-label="Shift date"
                type="date"
                value={shiftDate}
                onChange={(e) => setShiftDate(e.target.value)}
                className="rounded border border-slate-300 px-2.5 py-1.5 text-xs"
              />
              <div className="flex gap-1">
                <input
                  type="time"
                  aria-label="Start time"
                  value={startTime}
                  onChange={(e) => setStartTime(e.target.value)}
                  className="w-full rounded border border-slate-300 px-2 py-1.5 text-xs"
                />
                <input
                  type="time"
                  aria-label="End time"
                  value={endTime}
                  onChange={(e) => setEndTime(e.target.value)}
                  className="w-full rounded border border-slate-300 px-2 py-1.5 text-xs"
                />
              </div>
              {shiftDate.slice(5, 7) === '10' && (
                <label className="text-xs">
                  Repeated hour (if applicable)
                  <select
                    value={repeatedHour}
                    onChange={(e) => setRepeatedHour(e.target.value)}
                    className="block rounded border"
                  >
                    <option value="">Automatic</option>
                    <option>GMT</option>
                    <option>BST</option>
                  </select>
                </label>
              )}
              <button
                type="submit"
                disabled={createMutation.isPending}
                className="rounded bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700"
              >
                {createMutation.isPending ? 'Adding...' : 'Add Shift'}
              </button>
            </form>
          </CardContent>
        </Card>
      )}

      {editing && (
        <WorkforceTimeEditor
          shift={editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            void queryClient.invalidateQueries({ queryKey: ['week-schedule'] });
          }}
        />
      )}
      {employees && (
        <div className="flex items-center gap-2">
          <select
            aria-label="Filter schedule by employee"
            value={empFilter}
            onChange={(e) => setEmpFilter(e.target.value)}
            className="rounded border border-slate-300 bg-white px-3 py-1.5 text-xs"
          >
            <option value="">All employees</option>
            {employees.items.map((e) => (
              <option key={e.id} value={e.id}>
                {e.first_name} {e.last_name}
              </option>
            ))}
          </select>
        </div>
      )}

      {Boolean(shifts?.length) && (
        <div className="hidden overflow-x-auto rounded-xl border bg-white xl:block">
          <table className="w-full table-fixed text-left text-xs">
            <caption className="p-4 text-left text-base font-semibold">
              Weekly rota
            </caption>
            <thead className="border-y bg-slate-50">
              <tr>
                <th className="w-36 p-3">Employee</th>
                {days.map((day) => (
                  <th
                    key={day}
                    className={
                      day === londonDay(new Date())
                        ? 'bg-primary-50 p-2 text-primary-700'
                        : 'p-2'
                    }
                  >
                    {new Date(day + 'T12:00Z').toLocaleDateString('en-GB', {
                      weekday: 'short',
                      day: 'numeric',
                      timeZone: 'Europe/London',
                    })}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Array.from(employeesInWeek).map(([id, name]) => (
                <tr key={id ?? 'unassigned'} className="border-b">
                  <th className="p-3">{name}</th>
                  {days.map((day) => (
                    <td key={day} className="border-l p-1 align-top">
                      {shifts
                        ?.filter(
                          (shift) =>
                            shift.employee_id === id &&
                            londonDay(new Date(shift.starts_at)) === day
                        )
                        .map((shift) => (
                          <div
                            key={shift.id}
                            className="my-1 rounded border-l-2 border-primary-500 bg-primary-50 px-1.5 py-2 text-primary-700"
                          >
                            <span className="tabular-nums">
                              {londonTime.format(new Date(shift.starts_at))}–
                              {londonTime.format(new Date(shift.ends_at))}
                            </span>
                            <p>{shift.status}</p>
                          </div>
                        ))}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Card>
        <CardHeader>
          <CardTitle>Shift agenda</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <Loader label="Loading schedule…" />
          ) : isError ? (
            <p role="alert">
              Schedule unavailable.{' '}
              <button className="underline" onClick={() => void refetch()}>
                Retry
              </button>
            </p>
          ) : !shifts || shifts.length === 0 ? (
            <p className="text-sm text-slate-500">
              No shifts scheduled for this week.
            </p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {shifts.map((s) => (
                <li
                  key={s.id}
                  className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="font-medium text-slate-900">
                        {s.role_label} — {s.employee_name ?? 'Unassigned'}
                      </p>
                      <Badge
                        variant={
                          s.status === 'published' ? 'compliant' : 'neutral'
                        }
                      >
                        {s.status}
                      </Badge>
                    </div>
                    <p className="text-xs tabular-nums text-slate-500">
                      {new Date(s.starts_at).toLocaleString('en-GB', {
                        timeZone: 'Europe/London',
                        dateStyle: 'short',
                        timeStyle: 'short',
                      })}{' '}
                      →{' '}
                      {new Date(s.ends_at).toLocaleString('en-GB', {
                        timeZone: 'Europe/London',
                        dateStyle: 'short',
                        timeStyle: 'short',
                      })}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    {perms.has('schedule.update') &&
                      s.status !== 'cancelled' && (
                        <button
                          className="rounded border px-3 py-1 text-xs"
                          onClick={() => setEditing(s)}
                        >
                          Edit shift
                        </button>
                      )}
                    {perms.has('schedule.publish') && s.status === 'draft' && (
                      <button
                        type="button"
                        onClick={() =>
                          void publishShift(s.id)
                            .then(() =>
                              queryClient.invalidateQueries({
                                queryKey: ['week-schedule'],
                              })
                            )
                            .catch(() => toast.error('Unable to update shift.'))
                        }
                        className="rounded bg-primary-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-primary-700"
                      >
                        Publish
                      </button>
                    )}
                    {perms.has('schedule.update') &&
                      s.status !== 'cancelled' && (
                        <button
                          type="button"
                          onClick={() =>
                            void cancelShift(s.id)
                              .then(() =>
                                queryClient.invalidateQueries({
                                  queryKey: ['week-schedule'],
                                })
                              )
                              .catch(() =>
                                toast.error('Unable to update shift.')
                              )
                          }
                          className="rounded border border-slate-300 px-2.5 py-1 text-xs text-slate-600 hover:bg-slate-50"
                        >
                          Cancel
                        </button>
                      )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
