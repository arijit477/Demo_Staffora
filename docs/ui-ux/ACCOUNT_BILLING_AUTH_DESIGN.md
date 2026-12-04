# Billing, Notifications, Settings & Authentication (Stage UI.7)

Implemented in `frontend/src/features/billing/`, `frontend/src/features/notifications/`, `frontend/src/features/foundation/`, `frontend/src/features/businesses/`, and `frontend/src/features/auth/`.

## 1. Billing & Subscriptions (`BillingPage.tsx`, `BillingResultPages.tsx`)

- Stripe-inspired layout showing current subscription status, plan name, billing interval (`monthly` / `annual` toggle), employee/location usage limits, and test-mode labeling (`is_test_mode`).
- Preserves existing Stripe Checkout (`startCheckout`) and Customer Portal (`openBillingPortal`), plan changes, and `Modal` confirmation before scheduling cancellation.
- `BillingResultPages.tsx` preserves the distinction between submitted checkout and backend/webhook-confirmed subscription state.

## 2. Notifications & Preferences (`NotificationsPage.tsx`, `NotificationPanel.tsx`, `NotificationPreferencesPage.tsx`)

- **Header panel (`NotificationPanel.tsx`)**: Quick inbox drawer/modal with unread indicators and mark-as-read actions.
- **Full history (`NotificationsPage.tsx`)**: `Unread Only` toggle (`aria-pressed`), `Mark All Read`, and authorized deep links (`shift`, `leave_request`, `compliance_reminder`, `business_subscription`).
- **Preferences (`NotificationPreferencesPage.tsx`)**: In-app, email, and SMS toggles preserving backend `sms_opted_out` consent restrictions.

## 3. Business, Team & Account Settings

- `BusinessSettingsPage.tsx`: Definition-list (`<dl>`) tenant profile, `+ New Business` link, and permission-filtered workspace settings links.
- `TeamMembershipsPage.tsx` & `AccountSettingsPage.tsx`: Role/membership management and account session controls.

## 4. Authentication & Onboarding (`AuthLayout.tsx`, `LoginPage.tsx`, `RegisterPage.tsx`, `BusinessOnboardingPage.tsx`)

- **Desktop**: Split layout via `AuthLayout.tsx` with restrained `#0F2744` navy branded panel and focused form column.
- **Mobile**: Single-column layout with compact Staffora branding.
- **Validation & security**: `react-hook-form` + `zod` inline validation (`aria-invalid`, `aria-describedby`), password visibility toggle, fictional demo persona shortcuts on `/login` only, and `useUnsavedChanges` on `/onboarding`.
