# Workforce Management Interfaces (Stage UI.6)

Implemented in `frontend/src/features/workforce/`.

## 1. Shift Scheduling (`SchedulePage.tsx`, `WorkforceTimeEditor.tsx`)

- **Desktop weekly rota**: Custom CSS grid (`employee rows × 7 day columns`) with `Week starting DD/MM/YYYY` navigation, employee filter, shift status `Badge`, and restrained color coding.
- **Mobile agenda**: Responsive shift cards and daily agenda below desktop grid breakpoints so narrow screens avoid horizontal grid overflow.
- **Shift creation & editing**: Inline creation form + `WorkforceTimeEditor` modal/sheet (`Edit shift`, `Escape` to dismiss) for updating times with `londonInstant` (`Europe/London`) handling overnight shifts and DST ambiguity (`repeatedHour`), plus `Publish` and `Cancel` actions gated by `schedule.publish` / `schedule.update`.

## 2. Attendance (`AttendancePage.tsx`, `WorkforceTimeEditor.tsx`)

- **Personal clock controls**: `Clock In`, `Clock Out`, `Start Break`, `End Break` gated by `attendance.clock`, with live status `Badge` and `role="alert"` error feedback.
- **Operational summary & history**: Attendance dashboard metrics (`scheduled_today`, `clocked_in`, `on_break`, `pending_review`) and session list with `tabular-nums` UK timestamps and `Correct times` modal (`attendance.correct`).
- **Feedback**: `QueryFeedback` handles loading and retry states cleanly.

## 3. Leave Management, Availability & Settings

- **Leave (`LeaveManagementPage.tsx`)**: Leave balance summary, request submission form, and permission-gated `Approve` / `Reject` actions preserving atomic backend approval.
- **Availability (`AvailabilityPage.tsx`)**: Employee availability entries with UK date/time controls.
- **Workforce settings (`WorkforceSettingsPage.tsx`)**: Grouped policy settings (`default_timezone`, `max_weekly_hours`, `late_grace_minutes`) with contextual save feedback and `useUnsavedChanges` protection.
