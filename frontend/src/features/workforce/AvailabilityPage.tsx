import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { createAvailability, listAvailability } from '@/services/workforceApi';

const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

export function AvailabilityPage() {
  const queryClient = useQueryClient();
  const [dayOfWeek, setDayOfWeek] = useState(0);
  const [isAvailable, setIsAvailable] = useState(true);
  const [notes, setNotes] = useState('');

  const { data: items } = useQuery({
    queryKey: ['availability'],
    queryFn: listAvailability,
  });

  const mutation = useMutation({
    mutationFn: () =>
      createAvailability({
        day_of_week: dayOfWeek,
        is_available: isAvailable,
        notes: notes || undefined,
      }),
    onSuccess: () => {
      setNotes('');
      void queryClient.invalidateQueries({ queryKey: ['availability'] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-page-title font-semibold tracking-tight text-foreground">Availability</h1>
        <p className="mt-1 text-sm text-slate-600">
          Submit weekly availability preferences. Preferences are advisory and separate from
          approved leave.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Submit Availability</CardTitle>
        </CardHeader>
        <CardContent>
          <form
            className="flex flex-wrap items-center gap-3"
            onSubmit={(e) => {
              e.preventDefault();
              mutation.mutate();
            }}
          >
            <select
              aria-label="Day of week"
              value={dayOfWeek}
              onChange={(e) => setDayOfWeek(Number(e.target.value))}
              className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
            >
              {DAYS.map((d, idx) => (
                <option key={d} value={idx}>
                  {d}
                </option>
              ))}
            </select>
            <select
              aria-label="Availability status"
              value={isAvailable ? 'true' : 'false'}
              onChange={(e) => setIsAvailable(e.target.value === 'true')}
              className="rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
            >
              <option value="true">Available</option>
              <option value="false">Unavailable</option>
            </select>
            <input
              placeholder="Notes (optional)"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="rounded border border-slate-300 px-2.5 py-1.5 text-xs"
            />
            <button
              type="submit"
              disabled={mutation.isPending}
              className="rounded bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700"
            >
              Save
            </button>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardContent className="pt-5">
          {!items || items.length === 0 ? (
            <p className="text-sm text-slate-500">No availability preferences submitted.</p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {items.map((av) => (
                <li key={av.id} className="flex items-center justify-between py-2.5 text-sm">
                  <span>
                    {av.specific_date
                      ? av.specific_date
                      : av.day_of_week !== null
                        ? DAYS[av.day_of_week]
                        : 'General'}
                    {av.notes ? ` · ${av.notes}` : ''}
                  </span>
                  <Badge variant={av.is_available ? 'compliant' : 'warning'}>
                    {av.is_available ? 'Available' : 'Unavailable'}
                  </Badge>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
