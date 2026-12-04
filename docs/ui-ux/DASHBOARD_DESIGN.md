# Dashboard & Analytics Design (Stage UI.4)

Implemented in `frontend/src/features/foundation/DashboardOverviewPage.tsx`.

## 1. Hierarchy & Layout

1. **Header**: `Business overview` (`text-page-title`), active business name, and current UK date (`en-GB`, `Europe/London`).
2. **Feedback**: Unified loading state (`Loader`), non-blocking partial-failure banner (`role="alert"` with `Try again` refetch for failed queries), and onboarding link when no active membership exists.
3. **KPI Grid**: Responsive `grid-cols-2 xl:grid-cols-4` cards linking directly to underlying operational views:
   - `Employees` (total + active count, gated on `compliance.read`)
   - `Clocked in` (clocked in + scheduled today, gated on `attendance.read`)
   - `Leave requests` (pending review count, gated on `leave.read`)
   - `Notifications` (unread count, gated on `notification.read`)
4. **Actionable Panels (`xl:grid-cols-2`)**:
   - **Requires attention**: Prioritized queue of non-zero operational items (expired compliance records, documents requiring review, visas expiring soon, attendance awaiting review, pending leave requests) with direct navigation links.
   - **Workforce distribution**: Horizontal proportional bars for Active, On leave, and Draft employees out of `total_employees`.
5. **Workspace shortcuts**: Quick links to `/schedule`, `/attendance`, and `/leave`.

## 2. Data Integrity & Role Adaptation

- No fabricated growth percentages or mock metrics are displayed.
- Queries are strictly enabled by the user's membership permissions (`compliance.read`, `attendance.read`, `leave.read`, `notification.read`), preventing unauthorized organization-wide data fetches.
