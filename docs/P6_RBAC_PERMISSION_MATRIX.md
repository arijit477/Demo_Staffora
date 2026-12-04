# Staffora P6 — RBAC Permission Matrix

| Module | Permission | Super Admin | Business Admin | Manager | Employee |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Platform | `platform.business.manage` | Yes | - | - | - |
| Business | `business.read/update`, `membership.*` | - | Yes | Read only | `business.read` |
| Employees | `employee.read/update`, `employee.salary.*` | - | Yes | Read/Update (no salary) | - |
| Contracts/Docs | `contract.*`, `document.*` | - | Yes | Read/Upload | - |
| Compliance | `compliance.*`, `reminder.*` | - | Yes | Read / Reminder Manage | - |
| Scheduling | `schedule.read/create/update/publish/assign` | - | Yes | Yes | Own published shifts |
| Attendance | `attendance.read/clock/correct/review` | - | Yes (no self-correct) | Yes (no self-correct) | `attendance.clock` |
| Leave | `leave.read/request/approve/manage/balance.*` | - | Yes (no self-approve) | Read/Req/Approve (no self) | `leave.request`, `leave.balance.read` |
| Billing | `billing.read`, `billing.manage` | - | Yes | - | - |
| Notifications | `notification.read/manage/preferences.update` | - | Yes | Read + Prefs | Read + Prefs (own only) |
