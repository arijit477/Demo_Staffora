import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { Button } from '@/components/ui/Button';
import { Modal } from '@/components/ui/Modal';
import { createEmployeeContract, updateContract } from '@/services/hrApi';
import type { ContractResponse } from '@/types/hr';
import { londonDay } from '@/utils/ukDate';

export function ContractEditor({
  employeeId,
  contract,
  onClose,
  onSaved,
}: {
  employeeId: string;
  contract?: ContractResponse;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [title, setTitle] = useState(contract?.title ?? '');
  const [type, setType] = useState(contract?.contract_type ?? 'permanent');
  const [start, setStart] = useState(
    contract?.start_date ?? londonDay(new Date())
  );
  const [end, setEnd] = useState(contract?.end_date ?? '');
  const save = useMutation({
    mutationFn: () => {
      const values = {
        title,
        contract_type: type,
        start_date: start,
        end_date: end || undefined,
      };
      return contract
        ? updateContract(contract.id, { ...values, end_date: end || null })
        : createEmployeeContract(employeeId, { ...values, status: 'draft' });
    },
    onSuccess: onSaved,
  });
  return (
    <Modal label="Contract details" onClose={onClose}>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate();
        }}
        className="space-y-3 p-5 text-sm"
      >
        <h2 className="text-lg font-semibold">
          {contract ? 'Edit contract' : 'Create draft contract'}
        </h2>
        <label className="block">
          Title
          <input
            required
            minLength={2}
            maxLength={160}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="block w-full rounded-md border px-3"
          />
        </label>
        <label className="block">
          Type
          <select
            value={type}
            onChange={(e) => setType(e.target.value)}
            className="block w-full rounded-md border px-3"
          >
            {[
              'permanent',
              'fixed_term',
              'temporary',
              'casual',
              'zero_hours',
            ].map((option) => (
              <option value={option} key={option}>
                {option.replace('_', ' ')}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          Start date
          <input
            className="block rounded border px-2"
            type="date"
            required
            value={start}
            onChange={(e) => setStart(e.target.value)}
          />
        </label>
        <label className="block">
          End date (optional)
          <input
            type="date"
            className="block rounded border px-2"
            min={start}
            value={end}
            onChange={(e) => setEnd(e.target.value)}
          />
        </label>
        {save.error && (
          <p role="alert" className="text-status-critical">
            {save.error.message}
          </p>
        )}
        <div className="flex gap-2">
          <Button type="submit" pending={save.isPending}>
            Save contract
          </Button>
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
        </div>
      </form>
    </Modal>
  );
}
