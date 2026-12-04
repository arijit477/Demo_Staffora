# Staffora — Phase 3 API Documentation

**Base Prefix:** `/api/v1`  
All endpoints require an authenticated session (`HttpOnly` cookie + `X-CSRF-Token` on mutations, or `Authorization: Bearer`) and an active verified business context.

---

## 1. Employees & Employment Details
| Method | Path | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/employees` | `employee.read` | Server-side search (`search`), filter (`status`, `location_id`, `department`), sort, and pagination (`page`, `page_size`) |
| `POST` | `/employees` | `employee.update` | Create employee with non-sequential `EMP-XXXXXXXX` code and validated account/location/manager links |
| `GET` | `/employees/me` | Active member | Self-service: return linked employee profile in active business |
| `GET` | `/employees/{employee_id}` | `employee.read` | Get employee profile |
| `PATCH` | `/employees/{employee_id}` | `employee.update` | Update employee profile |
| `PATCH` | `/employees/{employee_id}/status` | `employee.update` | Validated lifecycle transition (`draft` -> `active` -> `on_leave`/`suspended`/`terminated` -> `archived`) |
| `GET` | `/employees/{employee_id}/employment` | `employee.read` | Get employment details (salary masked unless `employee.salary.read` is held) |
| `PUT` | `/employees/{employee_id}/employment` | `employee.update` (+ `employee.salary.update` if pay fields supplied) | Upsert employment details & append immutable `employee_employment_history` |
| `GET` | `/employees/{employee_id}/history` | `employee.read` | List immutable employment history |

## 2. Contracts
| Method | Path | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/employees/{employee_id}/contracts` | `contract.read` or self | List contracts for employee |
| `POST` | `/employees/{employee_id}/contracts` | `contract.update` | Create contract (`CNT-XXXXXXXX`) + v1 version |
| `GET` | `/contracts/{contract_id}` | `contract.read` or self | Get contract metadata + immutable version history |
| `PATCH` | `/contracts/{contract_id}` | `contract.update` | Update contract metadata/status |
| `POST` | `/contracts/{contract_id}/versions` | `contract.update` | Append new contract version without overwriting prior versions |
| `POST` | `/contracts/{contract_id}/archive` | `contract.update` | Archive contract |

## 3. Documents
| Method | Path | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/employees/{employee_id}/documents` | `document.read` or self | List documents (filterable by `category`) |
| `POST` | `/employees/{employee_id}/documents` | `document.upload` | Multipart upload with size, extension, MIME, and magic-byte validation |
| `GET` | `/documents/{document_id}` | `document.read` or self | Get document metadata + version history |
| `GET` | `/documents/{document_id}/download` | `document.read` or self | Authorized streaming download (`nosniff`, `no-store`, audited) |
| `POST` | `/documents/{document_id}/versions` | `document.upload` | Upload new version preserving prior versions |
| `POST` | `/documents/{document_id}/archive` | `document.archive` | Archive document (blocks future downloads) |

## 4. Right-to-Work, Visas & Compliance Overview
| Method | Path | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/employees/{employee_id}/right-to-work` | `compliance.read` or self | List RTW records with centralized `Europe/London` review status & non-legal disclaimer |
| `POST` | `/employees/{employee_id}/right-to-work` | `compliance.update` | Create RTW record + `employee_compliance_history` |
| `PATCH` | `/right-to-work/{record_id}` | `compliance.update` | Update RTW record + history |
| `GET` | `/employees/{employee_id}/visa-records` | `compliance.read` or self | List visa records with expiry classification |
| `POST` | `/employees/{employee_id}/visa-records` | `compliance.update` | Create visa record + history |
| `PATCH` | `/visa-records/{record_id}` | `compliance.update` | Update visa record + history |
| `GET` | `/employees/{employee_id}/compliance-history` | `compliance.read` or self | List immutable compliance history |
| `GET` | `/compliance/overview` | `compliance.read` | Categorized `urgent`, `upcoming`, `attention_required`, `planned` items + recent activity |

## 5. Reminders & HR Dashboard
| Method | Path | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/reminders` | `reminder.read` | List reminders (`status`, `priority`, `employee_id`, `overdue_only`) |
| `POST` | `/reminders` | `reminder.manage` | Create tenant-scoped reminder |
| `GET` | `/reminders/{reminder_id}` | `reminder.read` | Get reminder detail |
| `PATCH` | `/reminders/{reminder_id}` | `reminder.manage` | Update or assign reminder |
| `POST` | `/reminders/{reminder_id}/complete` | `reminder.manage` | Mark reminder completed with notes (audited) |
| `GET` | `/dashboard/hr-overview` | `employee.read` | Live DB-computed HR & compliance metrics |
