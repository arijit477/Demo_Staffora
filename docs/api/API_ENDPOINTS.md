# Staffora — API Endpoints Reference (Phase 2)

**Base Prefix:** `/api/v1`

---

## 1. Health & Readiness
| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Public | Application liveness, name, version, environment |
| `GET` | `/api/v1/health/ready` | Public | Database & Redis readiness (`503` when unconfigured/unavailable) |

## 2. Authentication
| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public (rate-limited) | Register user (`is_platform_admin` forced `false`) |
| `POST` | `/api/v1/auth/login` | Public (rate-limited) | Authenticate, create session + hashed refresh token, set HttpOnly + CSRF cookies |
| `POST` | `/api/v1/auth/refresh` | Refresh cookie/token (+CSRF if cookie) | Rotate refresh token; revoke token family & session on reuse |
| `POST` | `/api/v1/auth/logout` | Authenticated (+CSRF if cookie) | Revoke current session and clear cookies |
| `POST` | `/api/v1/auth/logout-all` | Authenticated (+CSRF if cookie) | Revoke all active sessions for user and clear cookies |
| `GET` | `/api/v1/auth/me` | Authenticated | Return safe user profile and active business memberships |

## 3. Businesses & Memberships
| Method | Path | Auth / Permission | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/businesses` | Authenticated | Atomically create business + owner `business_admin` membership |
| `GET` | `/api/v1/businesses` | Authenticated | List businesses with active membership for current user |
| `GET` | `/api/v1/businesses/{business_id}` | `business.read` | Get verified business details |
| `PATCH` | `/api/v1/businesses/{business_id}` | `business.update` | Update permitted business profile fields |
| `POST` | `/api/v1/businesses/{business_id}/switch` | Active membership | Verify membership and switch session's active business context |
| `GET` | `/api/v1/businesses/{business_id}/memberships` | `membership.read` | List memberships scoped to the verified business |
| `PATCH` | `/api/v1/businesses/{business_id}/memberships/{membership_id}/role` | `membership.update_role` | Update tenant member role (anti-escalation enforced) |
