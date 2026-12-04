# Application Shell & Navigation (Stage UI.3)

Implemented in `frontend/src/app/layouts/AppShell.tsx` and `frontend/src/app/router/AppRouter.tsx`.

## 1. Layout & Navigation Architecture

- **Skip link**: `"Skip to content"` targeting `#workspace-content` (`tabIndex={-1}`).
- **Collapsible desktop sidebar**: Sticky `h-dvh` sidebar (`248px` expanded, `64px` collapsed) with `PanelLeftClose` / `PanelLeftOpen` toggle and `title` tooltips in collapsed mode.
- **Grouped navigation**:
  - **Workspace**: Overview (`/`), Employees (`/employees`), Compliance (`/compliance`), Reminders (`/reminders`).
  - **Workforce**: Workforce Overview (`/workforce`), Schedule (`/schedule`), Attendance (`/attendance`), Leave Management (`/leave`), Availability (`/availability`).
  - **Administration**: Notifications (`/notifications`), Billing (`/billing`), Business settings (`/business-settings`), Workforce Settings (`/workforce-settings`), Team / memberships (`/team`), Account settings (`/account`).
- **Role/permission filtering**: Navigation items and command palette actions are filtered by `activeMembership.permissions` while backend authorization remains authoritative.
- **Mobile navigation**: Native `<dialog>` drawer (`Modal drawer`) triggered by `Menu` button below `lg` breakpoint.

## 2. Top Header, Business Switcher & Command Palette

- **Business switcher** (`BusinessSelector.tsx`): Displays available businesses and triggers server-verified tenant switching; `AppShell` keys on `[user?.id, user?.active_business_id]` in `AppRouter.tsx` to isolate tenant UI state.
- **Breadcrumbs**: Compact trail (`Workspace > Current Page`) above `<main>` content.
- **Command palette** (`Ctrl + K` / `Cmd + K` or header button): Uses `cmdk` inside `Modal` to filter and navigate to authorized routes and quick actions (e.g., `Add employee`, `Notification preferences`).
- **Notifications & Account menu**: Unread count badge (`30s` polling when `notification.read` is granted) opening `NotificationPanel`, plus user initials avatar opening the account modal (`Account settings`, `Sign out`).
