# HR & Compliance Interfaces (Stage UI.5)

Implemented across `frontend/src/features/employees/` and `frontend/src/features/compliance/`.

## 1. Employee Directory (`EmployeeDirectoryPage.tsx`)

- **Header**: Total matching employee count and permission-gated `Add Employee` action (`employee.update`).
- **Toolbar**: Search input (name, ID, email), status filter, and `@tanstack/react-table` column visibility menu (`lg+`).
- **Responsive presentation**: Full table on desktop (`tabular-nums`, identity link first, status `Badge`) and compact mobile-friendly column adaptation; server-side pagination (`page`, `page_size: 15`) and `Skeleton` loading states.

## 2. Employee Profile & Creation (`EmployeeProfilePage.tsx`, `EmployeeCreatePage.tsx`)

- **Profile tabs**: `overview`, `employment`, `contracts`, `documents`, `rtw`, `visas`, `history` — lazy-enabled by active tab and user permissions (`contract.read`, `document.read`, `compliance.read`).
- **Document management**: Category filter, search box (`Search documents`), upload with validation feedback, version display, and secure blob download (`downloadDocumentBlob`) without permanent public URLs.
- **Editing**: `ContractEditor.tsx` and `EmployeeContactEditor.tsx` use `Modal` dialogs/sheets; `EmployeeCreatePage.tsx` uses structured sections with `useUnsavedChanges` protection.

## 3. Compliance Centre & Reminders (`ComplianceDashboardPage.tsx`, `RemindersPage.tsx`)

- **Compliance dashboard**: Explicit Home Office record-keeping disclaimer, 4-card summary (Active/Total Employees, Expired Compliance Records, Visas/Contracts Expiring in 30d, Overdue/Pending Reminders), search filter, and categorized `BucketSection` lists (`urgent`, `attention_required`, `upcoming`, `planned`) with UK date formatting (`displayDate`).
- **Reminders**: Actionable reminder list with status badges and completion/dismissal feedback.
