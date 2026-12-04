import { Loader } from '@/components/ui/Loader';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import {
  getWorkforceSettings,
  updateWorkforceSettings,
} from '@/services/workforceApi';
import { useAuthStore } from '@/stores/authStore';

export function WorkforceSettingsPage() {
  const queryClient = useQueryClient();
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const canEdit =
    activeMembership?.permissions.includes('business.update') ?? false;
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const {
    data: settings,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: ['workforce-settings'],
    queryFn: getWorkforceSettings,
  });

  const mutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      updateWorkforceSettings(payload),
    onSuccess: () => {
      setSavedMsg('Workforce settings updated.');
      void queryClient.invalidateQueries({ queryKey: ['workforce-settings'] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-page-title font-semibold tracking-tight text-foreground">
          Workforce Settings
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Configure scheduling limits, attendance grace periods, and leave year
          rules.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Business Workforce Configuration</CardTitle>
        </CardHeader>
        <CardContent>
          {isError ? (
            <p role="alert">
              Settings are unavailable.{' '}
              <button className="underline" onClick={() => void refetch()}>
                Retry
              </button>
            </p>
          ) : isLoading || !settings ? (
            <Loader label="Loading workforce settings…" />
          ) : (
            <form
              className="grid gap-4 sm:grid-cols-2"
              onSubmit={(e) => {
                e.preventDefault();
                const fd = new FormData(e.currentTarget);
                mutation.mutate({
                  default_timezone: String(fd.get('default_timezone')),
                  max_weekly_hours: String(fd.get('max_weekly_hours')),
                  late_grace_minutes: Number(fd.get('late_grace_minutes')),
                });
              }}
            >
              <div>
                <label
                  htmlFor="default_timezone"
                  className="block text-xs font-medium text-slate-700"
                >
                  Default Timezone
                </label>
                <input
                  id="default_timezone"
                  name="default_timezone"
                  defaultValue={settings.default_timezone}
                  disabled={!canEdit}
                  className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
              <div>
                <label
                  htmlFor="max_weekly_hours"
                  className="block text-xs font-medium text-slate-700"
                >
                  Max Weekly Hours
                </label>
                <input
                  id="max_weekly_hours"
                  name="max_weekly_hours"
                  defaultValue={settings.max_weekly_hours}
                  disabled={!canEdit}
                  className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
              <div>
                <label
                  htmlFor="late_grace_minutes"
                  className="block text-xs font-medium text-slate-700"
                >
                  Late Grace Period (minutes)
                </label>
                <input
                  id="late_grace_minutes"
                  name="late_grace_minutes"
                  type="number"
                  defaultValue={settings.late_grace_minutes}
                  disabled={!canEdit}
                  className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
              {canEdit && (
                <div className="flex items-end">
                  <button
                    type="submit"
                    disabled={mutation.isPending}
                    className="rounded bg-primary-600 px-4 py-2 text-xs font-medium text-white hover:bg-primary-700"
                  >
                    Save Settings
                  </button>
                </div>
              )}
              {mutation.isError && (
                <p role="alert">Unable to save workforce settings.</p>
              )}
              {savedMsg && (
                <p className="text-xs text-emerald-700 sm:col-span-2">
                  {savedMsg}
                </p>
              )}
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
