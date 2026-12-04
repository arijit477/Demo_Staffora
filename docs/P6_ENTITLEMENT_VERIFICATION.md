# Staffora P6 — Subscription Entitlement Verification

- **Implementation**: `backend/app/modules/billing/entitlements.py` (`get_entitlement_snapshot`, `enforce_employee_limit`, `enforce_location_limit`, `require_feature`).
- **Separation from RBAC**: RBAC checks user role permissions; Entitlements check business plan capacity and subscription state.
- **Verified Behaviors**:
  - Active/trialing plans enforce `employee_limit` and `location_limit`.
  - `cancelled` / `unpaid` / `incomplete` subscriptions block creating new employees (`403 PermissionDeniedError`) while preserving read access (`GET /api/v1/employees` returns `200 OK`) so customer data is never locked out.
