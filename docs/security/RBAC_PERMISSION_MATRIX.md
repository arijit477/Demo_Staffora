# Staffora — RBAC Role & Permission Matrix

**Phase:** Phase 2 SaaS Foundation  
**Implementation:** `backend/app/modules/rbac/`, `backend/app/api/dependencies.py`

---

## 1. Roles

| Role Code | Scope | Description |
| :--- | :--- | :--- |
| `super_admin` | `platform` | Platform operator; manages tenant account status without unrestricted access to confidential employee HR/RTW records. |
| `business_admin` | `tenant` | Business owner/admin; full management of their own business, settings, and memberships. |
| `manager` | `tenant` | Location/shift supervisor; read-only business & membership visibility in Phase 2. |
| `employee` | `tenant` | Self-service staff role; minimal `business.read` context in Phase 2. |

---

## 2. Permission Matrix

| Permission Code | `super_admin` | `business_admin` | `manager` | `employee` |
| :--- | :---: | :---: | :---: | :---: |
| `platform.business.manage` | Yes | No | No | No |
| `business.read` | No (tenant-scoped) | Yes | Yes | Yes |
| `business.update` | No | Yes | No | No |
| `membership.read` | No | Yes | Yes | No |
| `membership.invite` | No | Yes | No | No |
| `membership.update_role` | No | Yes | No | No |
| `employee.read` *(Phase 3+)* | No | Yes | Yes | No |
| `employee.update` *(Phase 3+)* | No | Yes | No | No |
| `compliance.read` *(Phase 3+)* | No | Yes | Yes | No |
| `compliance.update` *(Phase 3+)* | No | Yes | No | No |

---

## 3. Anti-Escalation Rules Enforced on Backend
1. `PATCH /api/v1/businesses/{business_id}` never accepts role or membership fields.
2. `PATCH /api/v1/businesses/{business_id}/memberships/{membership_id}/role` rejects:
   - Assigning `super_admin` or any `platform`-scoped role.
   - Self-modification (`membership.user_id == current_user.id`).
   - Cross-tenant modification (membership must belong to the verified `business_id`).
