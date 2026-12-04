import { useUnsavedChanges } from '@/utils/useUnsavedChanges';
import { zodResolver } from '@hookform/resolvers/zod';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { ApiClientError } from '@/services/apiClient';
import { createEmployee } from '@/services/hrApi';

const createEmployeeSchema = z.object({
  first_name: z.string().trim().min(1, 'First name is required.'),
  last_name: z.string().trim().min(1, 'Last name is required.'),
  preferred_name: z.string().trim().optional(),
  email: z.string().trim().email('Valid email is required.'),
  phone: z.string().trim().optional(),
  date_of_birth: z.string().optional(),
  address_line_1: z.string().trim().min(2, 'Address line 1 is required.'),
  address_line_2: z.string().trim().optional(),
  city: z.string().trim().min(1, 'City is required.'),
  postcode: z.string().trim().min(2, 'Postcode is required.'),
  country: z.string().trim().length(2, 'Use 2-letter country code (e.g. GB).'),
  emergency_contact_name: z
    .string()
    .trim()
    .min(2, 'Emergency contact name is required.'),
  emergency_contact_relationship: z
    .string()
    .trim()
    .min(2, 'Relationship is required.'),
  emergency_contact_phone: z
    .string()
    .trim()
    .min(5, 'Emergency phone is required.'),
  emergency_contact_email: z
    .string()
    .trim()
    .email('Invalid email')
    .or(z.literal(''))
    .optional(),
  status: z.enum(['draft', 'active']),
});

type FormValues = z.infer<typeof createEmployeeSchema>;

export function EmployeeCreatePage() {
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isDirty, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(createEmployeeSchema),
    defaultValues: { country: 'GB', status: 'draft' },
  });

  useUnsavedChanges(isDirty && !isSubmitting);

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    try {
      const emp = await createEmployee({
        ...values,
        preferred_name: values.preferred_name || undefined,
        phone: values.phone || undefined,
        date_of_birth: values.date_of_birth || undefined,
        address_line_2: values.address_line_2 || undefined,
        emergency_contact_email: values.emergency_contact_email || undefined,
      });
      navigate(`/employees/${emp.id}`, { replace: true });
    } catch (err) {
      setServerError(
        err instanceof ApiClientError
          ? err.message
          : 'Unable to create employee profile.'
      );
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-page-title font-semibold tracking-tight text-foreground">
            Add Employee
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Create a tenant-scoped employee profile with personal, address, and
            emergency details.
          </p>
        </div>
        <Link
          to="/employees"
          className="text-sm font-medium text-slate-600 hover:underline"
        >
          Back to directory
        </Link>
      </div>

      {serverError && (
        <div
          role="alert"
          className="rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700"
        >
          {serverError}
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
        <Card>
          <CardHeader>
            <CardTitle>1. Personal &amp; Contact Information</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="emp-first"
                className="block text-sm font-medium text-slate-700"
              >
                First name
              </label>
              <input
                id="emp-first"
                aria-invalid={Boolean(errors.first_name)}
                aria-describedby={
                  errors.first_name ? 'first_name-error' : undefined
                }
                {...register('first_name')}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              {errors.first_name && (
                <p id="first_name-error" className="mt-1 text-xs text-rose-700">
                  {errors.first_name.message}
                </p>
              )}
            </div>
            <div>
              <label
                htmlFor="emp-last"
                className="block text-sm font-medium text-slate-700"
              >
                Last name
              </label>
              <input
                id="emp-last"
                aria-invalid={Boolean(errors.last_name)}
                aria-describedby={
                  errors.last_name ? 'last_name-error' : undefined
                }
                {...register('last_name')}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              {errors.last_name && (
                <p id="last_name-error" className="mt-1 text-xs text-rose-700">
                  {errors.last_name.message}
                </p>
              )}
            </div>
            <div>
              <label
                htmlFor="emp-email"
                className="block text-sm font-medium text-slate-700"
              >
                Email address
              </label>
              <input
                id="emp-email"
                type="email"
                aria-invalid={Boolean(errors.email)}
                aria-describedby={errors.email ? 'email-error' : undefined}
                {...register('email')}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              {errors.email && (
                <p id="email-error" className="mt-1 text-xs text-rose-700">
                  {errors.email.message}
                </p>
              )}
            </div>
            <div>
              <label
                htmlFor="emp-phone"
                className="block text-sm font-medium text-slate-700"
              >
                Phone (optional)
              </label>
              <input
                id="emp-phone"
                {...register('phone')}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label
                htmlFor="emp-status"
                className="block text-sm font-medium text-slate-700"
              >
                Initial status
              </label>
              <select
                id="emp-status"
                {...register('status')}
                className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="draft">Draft</option>
                <option value="active">Active</option>
              </select>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>2. Address</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label
                htmlFor="emp-addr1"
                className="block text-sm font-medium text-slate-700"
              >
                Address line 1
              </label>
              <input
                id="emp-addr1"
                aria-invalid={Boolean(errors.address_line_1)}
                aria-describedby={
                  errors.address_line_1 ? 'address_line_1-error' : undefined
                }
                {...register('address_line_1')}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              {errors.address_line_1 && (
                <p
                  id="address_line_1-error"
                  className="mt-1 text-xs text-rose-700"
                >
                  {errors.address_line_1.message}
                </p>
              )}
            </div>
            <div>
              <label
                htmlFor="emp-city"
                className="block text-sm font-medium text-slate-700"
              >
                City
              </label>
              <input
                id="emp-city"
                aria-invalid={Boolean(errors.city)}
                aria-describedby={errors.city ? 'city-error' : undefined}
                {...register('city')}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              {errors.city && (
                <p id="city-error" className="mt-1 text-xs text-rose-700">
                  {errors.city.message}
                </p>
              )}
            </div>
            <div>
              <label
                htmlFor="emp-postcode"
                className="block text-sm font-medium text-slate-700"
              >
                Postcode
              </label>
              <input
                id="emp-postcode"
                aria-invalid={Boolean(errors.postcode)}
                aria-describedby={
                  errors.postcode ? 'postcode-error' : undefined
                }
                {...register('postcode')}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              {errors.postcode && (
                <p id="postcode-error" className="mt-1 text-xs text-rose-700">
                  {errors.postcode.message}
                </p>
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>3. Emergency Contact</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="emp-ec-name"
                className="block text-sm font-medium text-slate-700"
              >
                Contact name
              </label>
              <input
                id="emp-ec-name"
                aria-invalid={Boolean(errors.emergency_contact_name)}
                aria-describedby={
                  errors.emergency_contact_name
                    ? 'emergency_contact_name-error'
                    : undefined
                }
                {...register('emergency_contact_name')}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              {errors.emergency_contact_name && (
                <p
                  id="emergency_contact_name-error"
                  className="mt-1 text-xs text-rose-700"
                >
                  {errors.emergency_contact_name.message}
                </p>
              )}
            </div>
            <div>
              <label
                htmlFor="emp-ec-rel"
                className="block text-sm font-medium text-slate-700"
              >
                Relationship
              </label>
              <input
                id="emp-ec-rel"
                aria-invalid={Boolean(errors.emergency_contact_relationship)}
                aria-describedby={
                  errors.emergency_contact_relationship
                    ? 'emergency_contact_relationship-error'
                    : undefined
                }
                {...register('emergency_contact_relationship')}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              {errors.emergency_contact_relationship && (
                <p
                  id="emergency_contact_relationship-error"
                  className="mt-1 text-xs text-rose-700"
                >
                  {errors.emergency_contact_relationship.message}
                </p>
              )}
            </div>
            <div>
              <label
                htmlFor="emp-ec-phone"
                className="block text-sm font-medium text-slate-700"
              >
                Phone number
              </label>
              <input
                id="emp-ec-phone"
                aria-invalid={Boolean(errors.emergency_contact_phone)}
                aria-describedby={
                  errors.emergency_contact_phone
                    ? 'emergency_contact_phone-error'
                    : undefined
                }
                {...register('emergency_contact_phone')}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              {errors.emergency_contact_phone && (
                <p
                  id="emergency_contact_phone-error"
                  className="mt-1 text-xs text-rose-700"
                >
                  {errors.emergency_contact_phone.message}
                </p>
              )}
            </div>
          </CardContent>
        </Card>

        <button
          type="submit"
          disabled={isSubmitting}
          className="rounded-md bg-primary-600 px-5 py-2 text-sm font-medium text-white shadow-sm hover:bg-primary-700 disabled:opacity-60"
        >
          {isSubmitting ? 'Saving...' : 'Create Employee'}
        </button>
      </form>
    </div>
  );
}
