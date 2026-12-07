import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Loader } from '@/components/ui/Loader';
import { useAuthStore } from '@/stores/authStore';

export function AccountSettingsPage() {
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const logoutAll = useAuthStore((s) => s.logoutAll);
  const [pendingAction, setPendingAction] = useState<'logout' | 'logoutAll' | null>(null);

  const handleLogout = async () => {
    if (pendingAction) return;
    setPendingAction('logout');
    try {
      await logout();
      navigate('/login', { replace: true });
    } finally {
      setPendingAction(null);
    }
  };

  const handleLogoutAll = async () => {
    if (pendingAction) return;
    setPendingAction('logoutAll');
    try {
      await logoutAll();
      navigate('/login', { replace: true });
    } finally {
      setPendingAction(null);
    }
  };

  if (pendingAction) {
    return (
      <Loader
        label={pendingAction === 'logoutAll' ? 'Revoking all sessions…' : 'Signing out…'}
        fullPage
      />
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-page-title font-semibold tracking-tight text-foreground">Account Settings</h1>
        <p className="mt-1 text-sm text-slate-600">Manage your identity and active sessions.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Profile &amp; Sessions</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="text-sm">
            <p className="font-medium text-slate-900">{user?.full_name}</p>
            <p className="text-slate-500">{user?.email}</p>
          </div>
          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => void handleLogout()}
              className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Sign out
            </button>
            <button
              type="button"
              onClick={() => void handleLogoutAll()}
              className="rounded-md bg-rose-600 px-4 py-2 text-sm font-medium text-white hover:bg-rose-700"
            >
              Revoke all sessions
            </button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
