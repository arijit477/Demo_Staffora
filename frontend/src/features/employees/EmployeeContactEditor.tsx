import { useMutation } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { toast } from 'sonner';
import { Modal } from '@/components/ui/Modal';
import { Button } from '@/components/ui/Button';
import { updateEmployeeContact } from '@/services/hrApi';
import type { EmployeeResponse } from '@/types/hr';

type Contact = Pick<
  EmployeeResponse,
  'first_name' | 'last_name' | 'phone' | 'email'
>;
export function EmployeeContactEditor({
  employee,
  onClose,
  onSaved,
}: {
  employee: EmployeeResponse;
  onClose: () => void;
  onSaved: () => void;
}) {
  const {
    register,
    handleSubmit,
    formState: { isDirty },
  } = useForm<Contact>({
    defaultValues: {
      first_name: employee.first_name,
      last_name: employee.last_name,
      email: employee.email,
      phone: employee.phone,
    },
  });
  const save = useMutation({
    mutationFn: (values: Contact) =>
      updateEmployeeContact(employee.id, {
        ...values,
        phone: values.phone || null,
      }),
    onSuccess: () => {
      toast.success('Employee details saved');
      onSaved();
    },
  });
  const dismiss = () => {
    if (
      !save.isPending &&
      (!isDirty || window.confirm('Discard unsaved employee details?'))
    )
      onClose();
  };
  return (
    <Modal label="Edit employee" onClose={dismiss}>
      <form
        onSubmit={handleSubmit((values) => save.mutate(values))}
        className="space-y-4 p-5 text-sm"
      >
        <h2 className="text-lg font-semibold">Edit employee</h2>
        {(['first_name', 'last_name', 'email', 'phone'] as const).map(
          (field) => (
            <label key={field} className="block font-medium">
              {
                {
                  first_name: 'First name',
                  last_name: 'Last name',
                  email: 'Email address',
                  phone: 'Phone (optional)',
                }[field]
              }
              <input
                {...register(field)}
                type={
                  field === 'email'
                    ? 'email'
                    : field === 'phone'
                      ? 'tel'
                      : 'text'
                }
                required={field !== 'phone'}
                maxLength={
                  field === 'phone' ? 30 : field === 'email' ? 254 : 80
                }
                className="mt-1 block w-full rounded-md border px-3"
              />
            </label>
          )
        )}
        {save.error && (
          <p role="alert" className="text-status-critical">
            {save.error.message}
          </p>
        )}
        <div className="flex gap-2">
          <Button pending={save.isPending} type="submit">
            Save changes
          </Button>
          <Button variant="outline" onClick={dismiss}>
            Cancel
          </Button>
        </div>
      </form>
    </Modal>
  );
}
