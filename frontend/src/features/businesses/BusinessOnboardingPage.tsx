import { useUnsavedChanges } from '@/utils/useUnsavedChanges';
import { zodResolver } from '@hookform/resolvers/zod';
import { Building2 } from 'lucide-react';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { ApiClientError } from '@/services/apiClient';
import { createBusiness } from '@/services/businessApi';
import { useAuthStore } from '@/stores/authStore';

const businessSchema = z.object({
  name: z.string().trim().min(2, 'Business name is required.'),
  business_type: z.string().trim().min(2, 'Business type is required.'),
  business_email: z.string().trim().email('Valid business email is required.'),
  contact_number: z.string().trim().optional(),
  address_line_1: z.string().trim().min(2, 'Address is required.'),
  city: z.string().trim().optional(),
  postcode: z.string().trim().min(2, 'Postcode is required.'),
  country: z
    .string()
    .trim()
    .length(2, 'Use a 2-letter country code (e.g. GB).'),
  timezone: z.string().trim().min(2, 'Timezone is required.'),
});

type BusinessFormValues = z.infer<typeof businessSchema>;

const BUSINESS_TYPES = [
  'Restaurant',
  'Takeaway',
  'Barbershop',
  'Hair Salon',
  'Cafe / Bakery',
  'Retail / Other UK SMB',
];

export function BusinessOnboardingPage() {
  const navigate = useNavigate();
  const refreshUser = useAuthStore((s) => s.refreshUser);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isDirty, isSubmitting },
  } = useForm<BusinessFormValues>({
    resolver: zodResolver(businessSchema),
    defaultValues: {
      business_type: 'Restaurant',
      country: 'GB',
      timezone: 'Europe/London',
    },
  });

  useUnsavedChanges(isDirty && !isSubmitting);

  const onSubmit = async (values: BusinessFormValues) => {
    setServerError(null);
    try {
      await createBusiness({
        ...values,
        contact_number: values.contact_number || undefined,
        city: values.city || undefined,
      });
      await refreshUser();
      navigate('/', { replace: true });
    } catch (err) {
      if (err instanceof ApiClientError) {
        setServerError(err.message);
      } else {
        setServerError('Unable to create business right now.');
      }
    }
  };

  return (
    <div className="mx-auto max-w-3xl py-2">
      <div className="rounded-xl border border-surface-border bg-white p-4 sm:p-8">
        <div className="flex items-center gap-2.5 text-navy">
          <Building2 className="h-5 w-5 text-primary-600" aria-hidden="true" />
          <h1 className="text-page-title font-semibold text-foreground">
            Set up your business
          </h1>
        </div>
        <p className="mt-1 text-sm text-slate-600">
          Set up the workspace you will manage as business administrator.
        </p>

        {serverError && (
          <div
            role="alert"
            className="mt-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700"
          >
            {serverError}
          </div>
        )}

        <form
          onSubmit={handleSubmit(onSubmit)}
          className="mt-5 grid gap-4 sm:grid-cols-2"
          noValidate
        >
          <div className="sm:col-span-2">
            <label
              htmlFor="biz-name"
              className="block text-sm font-medium text-slate-700"
            >
              Business name
            </label>
            <input
              id="biz-name"
              type="text"
              placeholder="e.g. Camden Spice Kitchen"
              aria-invalid={Boolean(errors.name)}
              aria-describedby={errors.name ? 'name-error' : undefined}
              {...register('name')}
              className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-primary-600 focus:outline-none focus:ring-2 focus:ring-primary-600/30"
            />
            {errors.name && (
              <p id="name-error" className="mt-1 text-xs text-rose-700">
                {errors.name.message}
              </p>
            )}
          </div>

          <div>
            <label
              htmlFor="biz-type"
              className="block text-sm font-medium text-slate-700"
            >
              Business type
            </label>
            <select
              id="biz-type"
              aria-invalid={Boolean(errors.business_type)}
              aria-describedby={
                errors.business_type ? 'business_type-error' : undefined
              }
              {...register('business_type')}
              className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm focus:border-primary-600 focus:outline-none focus:ring-2 focus:ring-primary-600/30"
            >
              {BUSINESS_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
            {errors.business_type && (
              <p
                id="business_type-error"
                className="mt-1 text-xs text-rose-700"
              >
                {errors.business_type.message}
              </p>
            )}
          </div>

          <div>
            <label
              htmlFor="biz-email"
              className="block text-sm font-medium text-slate-700"
            >
              Business email
            </label>
            <input
              id="biz-email"
              type="email"
              aria-invalid={Boolean(errors.business_email)}
              aria-describedby={
                errors.business_email ? 'business_email-error' : undefined
              }
              {...register('business_email')}
              className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-primary-600 focus:outline-none focus:ring-2 focus:ring-primary-600/30"
            />
            {errors.business_email && (
              <p
                id="business_email-error"
                className="mt-1 text-xs text-rose-700"
              >
                {errors.business_email.message}
              </p>
            )}
          </div>

          <div>
            <label
              htmlFor="biz-phone"
              className="block text-sm font-medium text-slate-700"
            >
              Contact number (optional)
            </label>
            <input
              id="biz-phone"
              type="tel"
              {...register('contact_number')}
              className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-primary-600 focus:outline-none focus:ring-2 focus:ring-primary-600/30"
            />
          </div>

          <div>
            <label
              htmlFor="biz-postcode"
              className="block text-sm font-medium text-slate-700"
            >
              Postcode
            </label>
            <input
              id="biz-postcode"
              type="text"
              placeholder="e.g. NW1 0JH"
              aria-invalid={Boolean(errors.postcode)}
              aria-describedby={errors.postcode ? 'postcode-error' : undefined}
              {...register('postcode')}
              className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-primary-600 focus:outline-none focus:ring-2 focus:ring-primary-600/30"
            />
            {errors.postcode && (
              <p id="postcode-error" className="mt-1 text-xs text-rose-700">
                {errors.postcode.message}
              </p>
            )}
          </div>

          <div className="sm:col-span-2">
            <label
              htmlFor="biz-address"
              className="block text-sm font-medium text-slate-700"
            >
              Address
            </label>
            <input
              id="biz-address"
              type="text"
              aria-invalid={Boolean(errors.address_line_1)}
              aria-describedby={
                errors.address_line_1 ? 'address_line_1-error' : undefined
              }
              {...register('address_line_1')}
              className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-primary-600 focus:outline-none focus:ring-2 focus:ring-primary-600/30"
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
              htmlFor="biz-city"
              className="block text-sm font-medium text-slate-700"
            >
              City (optional)
            </label>
            <input
              id="biz-city"
              type="text"
              {...register('city')}
              className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-primary-600 focus:outline-none focus:ring-2 focus:ring-primary-600/30"
            />
          </div>

          <div>
            <label
              htmlFor="biz-country"
              className="block text-sm font-medium text-slate-700"
            >
              Country
            </label>
            <input
              id="biz-country"
              type="text"
              maxLength={2}
              aria-invalid={Boolean(errors.country)}
              aria-describedby={errors.country ? 'country-error' : undefined}
              {...register('country')}
              className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm uppercase focus:border-primary-600 focus:outline-none focus:ring-2 focus:ring-primary-600/30"
            />
            {errors.country && (
              <p id="country-error" className="mt-1 text-xs text-rose-700">
                {errors.country.message}
              </p>
            )}
          </div>

          <div className="sm:col-span-2">
            <label
              htmlFor="biz-tz"
              className="block text-sm font-medium text-slate-700"
            >
              Timezone
            </label>
            <input
              id="biz-tz"
              type="text"
              {...register('timezone')}
              className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-primary-600 focus:outline-none focus:ring-2 focus:ring-primary-600/30"
            />
          </div>

          <div className="sm:col-span-2">
            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-600 focus:ring-offset-2 disabled:opacity-60"
            >
              {isSubmitting
                ? 'Creating business...'
                : 'Create business workspace'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
