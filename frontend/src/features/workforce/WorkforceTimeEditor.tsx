import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { Button } from '@/components/ui/Button';
import { Modal } from '@/components/ui/Modal';
import { correctAttendance, updateShift } from '@/services/workforceApi';
import type {
  AttendanceSessionResponse,
  ShiftResponse,
} from '@/types/workforce';
import { londonInput, londonInstant } from '@/utils/ukDate';

type Props = (
  | { shift: ShiftResponse; session?: never }
  | { session: AttendanceSessionResponse; shift?: never }
) & { onClose: () => void; onSaved: () => void };
export function WorkforceTimeEditor({
  shift,
  session,
  onClose,
  onSaved,
}: Props) {
  const originalStart = shift?.starts_at ?? session?.clock_in_at ?? '';
  const originalEnd = shift?.ends_at ?? session?.clock_out_at;
  const [start, setStart] = useState(londonInput(originalStart));
  const [end, setEnd] = useState(originalEnd ? londonInput(originalEnd) : '');
  const [role, setRole] = useState(shift?.role_label ?? '');
  const [reason, setReason] = useState('');
  const [offset, setOffset] = useState('');
  const mutation = useMutation({
    mutationFn: async () => {
      const from = londonInstant(start, originalStart, offset);
      const to = end
        ? londonInstant(end, originalEnd ?? undefined, offset)
        : undefined;
      if (to && Date.parse(to) <= Date.parse(from))
        throw new Error('End time must follow start time.');
      if (shift && to)
        await updateShift(shift.id, {
          role_label: role,
          starts_at: from,
          ends_at: to,
        });
      if (session) {
        if (from === originalStart && to === (originalEnd ?? undefined))
          throw new Error('Change a time before submitting a correction.');
        await correctAttendance(session.id, {
          clock_in_at: from === originalStart ? undefined : from,
          clock_out_at: to === originalEnd ? undefined : to,
          reason,
        });
      }
    },
    onSuccess: onSaved,
  });
  const title = shift ? 'Edit shift' : 'Correct attendance';
  return (
    <Modal label={title} onClose={onClose} drawer>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          mutation.mutate();
        }}
        className="space-y-4 p-5 text-sm"
      >
        <h2 className="text-xl font-semibold">{title}</h2>
        <p className="text-muted-foreground">
          Times are shown in Europe/London.
        </p>
        {shift && (
          <label className="block">
            Role
            <input
              className="block w-full rounded-md border px-2"
              required
              minLength={2}
              value={role}
              onChange={(e) => setRole(e.target.value)}
            />
          </label>
        )}
        <label className="block">
          Start
          <input
            className="block w-full rounded-md border px-2"
            type="datetime-local"
            required
            value={start}
            onChange={(e) => setStart(e.target.value)}
          />
        </label>
        <label className="block">
          End
          <input
            className="block w-full rounded-md border px-2"
            type="datetime-local"
            required={Boolean(shift || originalEnd)}
            value={end}
            onChange={(e) => setEnd(e.target.value)}
          />
        </label>
        <details>
          <summary>UK clock change</summary>
          <label>
            Repeated hour
            <select
              value={offset}
              onChange={(e) => setOffset(e.target.value)}
              className="block rounded border"
            >
              <option value="">Choose if needed</option>
              <option>BST</option>
              <option>GMT</option>
            </select>
          </label>
        </details>
        {session && (
          <label className="block">
            Reason for correction
            <textarea
              className="block w-full rounded border p-2"
              required
              minLength={3}
              maxLength={500}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
          </label>
        )}
        {mutation.error && (
          <p role="alert" className="text-status-critical">
            {mutation.error.message}
          </p>
        )}
        <div className="flex gap-2">
          <Button type="submit" pending={mutation.isPending}>
            Save changes
          </Button>
          <Button
            variant="outline"
            disabled={mutation.isPending}
            onClick={onClose}
          >
            Close
          </Button>
        </div>
      </form>
    </Modal>
  );
}
