import { lazy, Suspense, useEffect } from 'react';
import { Outlet, Route, Routes } from 'react-router-dom';
import { AppShell } from '@/app/layouts/AppShell';
import { ProtectedRoute } from '@/app/router/ProtectedRoute';
import { LoginPage } from '@/features/auth/LoginPage';
import { RegisterPage } from '@/features/auth/RegisterPage';

import {
  BillingCancelPage,
  BillingSuccessPage,
} from '@/features/billing/BillingResultPages';
import { BusinessOnboardingPage } from '@/features/businesses/BusinessOnboardingPage';

import { RemindersPage } from '@/features/compliance/RemindersPage';
import { EmployeeCreatePage } from '@/features/employees/EmployeeCreatePage';

import { AccountSettingsPage } from '@/features/foundation/AccountSettingsPage';
import { BusinessSettingsPage } from '@/features/foundation/BusinessSettingsPage';
import { DashboardOverviewPage } from '@/features/foundation/DashboardOverviewPage';
import { NotFoundPage } from '@/features/foundation/NotFoundPage';
import { TeamMembershipsPage } from '@/features/foundation/TeamMembershipsPage';
import { NotificationPreferencesPage } from '@/features/notifications/NotificationPreferencesPage';
import { NotificationsPage } from '@/features/notifications/NotificationsPage';

import { AvailabilityPage } from '@/features/workforce/AvailabilityPage';

import { WorkforceOverviewPage } from '@/features/workforce/WorkforceOverviewPage';
import { WorkforceSettingsPage } from '@/features/workforce/WorkforceSettingsPage';
import { useAuthStore } from '@/stores/authStore';

import { Loader } from '@/components/ui/Loader';

const EmployeeDirectoryPage = lazy(() =>
  import('@/features/employees/EmployeeDirectoryPage').then((module) => ({
    default: module.EmployeeDirectoryPage,
  }))
);
const EmployeeProfilePage = lazy(() =>
  import('@/features/employees/EmployeeProfilePage').then((module) => ({
    default: module.EmployeeProfilePage,
  }))
);
const BillingPage = lazy(() =>
  import('@/features/billing/BillingPage').then((module) => ({
    default: module.BillingPage,
  }))
);
const ComplianceDashboardPage = lazy(() =>
  import('@/features/compliance/ComplianceDashboardPage').then((module) => ({
    default: module.ComplianceDashboardPage,
  }))
);
const SchedulePage = lazy(() =>
  import('@/features/workforce/SchedulePage').then((module) => ({
    default: module.SchedulePage,
  }))
);
const AttendancePage = lazy(() =>
  import('@/features/workforce/AttendancePage').then((module) => ({
    default: module.AttendancePage,
  }))
);
const LeaveManagementPage = lazy(() =>
  import('@/features/workforce/LeaveManagementPage').then((module) => ({
    default: module.LeaveManagementPage,
  }))
);

function AuthenticatedLayout() {
  const identity = useAuthStore((state) =>
    [state.user?.id, state.user?.active_business_id].join(':')
  );
  return (
    <ProtectedRoute>
      <AppShell key={identity}>
        <Suspense fallback={<Loader label="Opening page…" />}>
          <Outlet />
        </Suspense>
      </AppShell>
    </ProtectedRoute>
  );
}

export function AppRouter() {
  const initializeAuth = useAuthStore((s) => s.initializeAuth);

  useEffect(() => {
    void initializeAuth();
  }, [initializeAuth]);

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      <Route element={<AuthenticatedLayout />}>
        <Route path="/" element={<DashboardOverviewPage />} />
        <Route path="/onboarding" element={<BusinessOnboardingPage />} />
        <Route path="/employees" element={<EmployeeDirectoryPage />} />
        <Route path="/employees/new" element={<EmployeeCreatePage />} />
        <Route
          path="/employees/:employeeId"
          element={<EmployeeProfilePage />}
        />
        <Route path="/compliance" element={<ComplianceDashboardPage />} />
        <Route path="/reminders" element={<RemindersPage />} />
        <Route path="/workforce" element={<WorkforceOverviewPage />} />
        <Route path="/schedule" element={<SchedulePage />} />
        <Route path="/attendance" element={<AttendancePage />} />
        <Route path="/leave" element={<LeaveManagementPage />} />
        <Route path="/availability" element={<AvailabilityPage />} />
        <Route path="/workforce-settings" element={<WorkforceSettingsPage />} />
        <Route path="/billing" element={<BillingPage />} />
        <Route path="/billing/success" element={<BillingSuccessPage />} />
        <Route path="/billing/cancel" element={<BillingCancelPage />} />
        <Route path="/notifications" element={<NotificationsPage />} />
        <Route
          path="/notification-preferences"
          element={<NotificationPreferencesPage />}
        />
        <Route path="/business-settings" element={<BusinessSettingsPage />} />
        <Route path="/team" element={<TeamMembershipsPage />} />
        <Route path="/account" element={<AccountSettingsPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
