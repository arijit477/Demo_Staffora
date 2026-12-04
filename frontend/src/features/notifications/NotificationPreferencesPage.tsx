import { Loader } from '@/components/ui/Loader';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { ApiClientError } from '@/services/apiClient';
import {
  getNotificationPreferences,
  updateNotificationPreferences,
} from '@/services/notificationsApi';

export function NotificationPreferencesPage() {
  const queryClient = useQueryClient();
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const {
    data: prefs,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: ['notification-preferences'],
    queryFn: getNotificationPreferences,
  });

  const updateMutation = useMutation({
    mutationFn: updateNotificationPreferences,
    onSuccess: () => {
      setErrorMsg(null);
      setSavedMsg('Notification preferences saved.');
      void queryClient.invalidateQueries({
        queryKey: ['notification-preferences'],
      });
    },
    onError: (err) => {
      setErrorMsg(
        err instanceof ApiClientError
          ? err.message
          : 'Unable to save preferences.'
      );
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-page-title font-semibold tracking-tight text-foreground">
          Notification Preferences
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Control how you receive operational alerts. Essential account security
          and billing notices remain active.
        </p>
      </div>

      {savedMsg && (
        <div className="rounded-md border border-primary-200 bg-primary-50 px-4 py-2.5 text-sm text-primary-800">
          {savedMsg}
        </div>
      )}
      {errorMsg && (
        <div
          role="alert"
          className="rounded-md border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm text-rose-800"
        >
          {errorMsg}
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Channel Settings</CardTitle>
        </CardHeader>
        <CardContent>
          {isError ? (
            <p role="alert">
              Unable to load preferences.{' '}
              <button className="underline" onClick={() => void refetch()}>
                Retry
              </button>
            </p>
          ) : isLoading || !prefs ? (
            <Loader label="Loading preferences…" />
          ) : (
            <div className="space-y-4 text-sm">
              <label className="flex items-center justify-between">
                <span>In-App Notifications</span>
                <input
                  type="checkbox"
                  role="switch"
                  disabled={updateMutation.isPending}
                  className="size-5 accent-primary-600"
                  checked={prefs.in_app_enabled}
                  onChange={(e) =>
                    updateMutation.mutate({ in_app_enabled: e.target.checked })
                  }
                />
              </label>

              <label className="flex items-center justify-between">
                <span>Transactional Email Notifications</span>
                <input
                  type="checkbox"
                  role="switch"
                  disabled={updateMutation.isPending}
                  className="size-5 accent-primary-600"
                  checked={prefs.email_enabled}
                  onChange={(e) =>
                    updateMutation.mutate({ email_enabled: e.target.checked })
                  }
                />
              </label>

              <div className="flex items-center justify-between border-t border-slate-100 pt-3">
                <div>
                  <p>SMS Notifications</p>
                  <p className="text-xs text-slate-500">
                    {prefs.sms_opted_out
                      ? 'Opted out permanently — SMS will not be re-enabled automatically.'
                      : 'Requires explicit consent and verified mobile number.'}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {prefs.sms_opted_out ? (
                    <Badge variant="warning">Opted Out</Badge>
                  ) : (
                    <>
                      <input
                        type="checkbox"
                        role="switch"
                        disabled={updateMutation.isPending}
                        className="size-5 accent-primary-600"
                        aria-label="Enable SMS Notifications"
                        checked={prefs.sms_enabled}
                        onChange={(e) =>
                          updateMutation.mutate({
                            sms_enabled: e.target.checked,
                          })
                        }
                      />
                      <button
                        type="button"
                        onClick={() =>
                          updateMutation.mutate({ sms_opted_out: true })
                        }
                        className="rounded border border-rose-300 px-2.5 py-1 text-xs text-rose-700 hover:bg-rose-50"
                      >
                        Opt Out of SMS
                      </button>
                    </>
                  )}
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
