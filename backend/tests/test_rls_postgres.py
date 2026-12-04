"""Phase 2.1 PostgreSQL Row-Level Security (RLS) integration tests.

Executes against a real PostgreSQL instance (TEST_DATABASE_URL or configured
Neon dev DATABASE_URL) using a dedicated NOBYPASSRLS application role
(`staffora_app`) and pooled connection reuse (`pool_size=1`).
Never substituted with SQLite.
"""

import os
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings, get_settings
from app.core.security import hash_password
from app.database.session import get_db, prepare_asyncpg_url
from app.main import create_app
from app.modules.rbac.models import Role


def _resolve_pg_url() -> str | None:
    return os.getenv("TEST_DATABASE_URL") or get_settings().database_url


PG_URL = _resolve_pg_url()

pytestmark = pytest.mark.skipif(
    not PG_URL,
    reason="BLOCKED: Neither TEST_DATABASE_URL nor DATABASE_URL (PostgreSQL) is configured.",
)


@pytest.fixture
async def pg_engine() -> AsyncIterator[AsyncEngine]:
    assert PG_URL is not None
    db_url, connect_args = prepare_asyncpg_url(PG_URL)
    # pool_size=1, max_overflow=0 forces connection reuse across consecutive transactions
    engine = create_async_engine(
        db_url,
        pool_size=1,
        max_overflow=0,
        connect_args=connect_args,
    )

    # Ensure separated NOBYPASSRLS application role `staffora_app` exists
    async with engine.begin() as conn:
        await conn.execute(
            text(
                "DO $$ BEGIN "
                "IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'staffora_app') THEN "
                "CREATE ROLE staffora_app NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS; "
                "END IF; "
                "END $$;"
            )
        )
        await conn.execute(text("GRANT staffora_app TO CURRENT_USER;"))
        await conn.execute(text("GRANT USAGE ON SCHEMA public TO staffora_app;"))
        await conn.execute(
            text(
                "GRANT SELECT, INSERT, UPDATE, DELETE ON "
                "users, user_sessions, refresh_tokens, businesses, "
                "business_locations, user_business_memberships, "
                "employees, employee_employment_details, employee_documents, "
                "employee_contracts, employee_right_to_work_records, "
                "employee_visa_records, compliance_reminders, "
                "workforce_settings, shifts, employee_availability, "
                "attendance_sessions, attendance_breaks, leave_types, "
                "leave_requests, employee_leave_balances, "
                "subscription_plans, billing_customers, business_subscriptions, "
                "billing_invoices, billing_events, notifications, "
                "notification_preferences, notification_templates, "
                "notification_outbox, notification_deliveries TO staffora_app;"
            )
        )
        await conn.execute(
            text("GRANT SELECT ON roles, permissions, role_permissions TO staffora_app;")
        )
        await conn.execute(
            text(
                "GRANT SELECT, INSERT ON "
                "audit_logs, employee_employment_history, employee_document_versions, "
                "employee_contract_versions, employee_compliance_history, "
                "attendance_corrections, leave_decisions, "
                "leave_balance_transactions, subscription_history TO staffora_app;"
            )
        )
        await conn.execute(text("REVOKE UPDATE, DELETE ON audit_logs FROM staffora_app;"))

    try:
        yield engine
    finally:
        await engine.dispose()


async def test_postgres_rls_all_cross_tenant_and_pool_scenarios(pg_engine: AsyncEngine) -> None:
    factory = async_sessionmaker(bind=pg_engine, class_=AsyncSession, expire_on_commit=False)

    user_a_id = uuid4()
    user_b_id = uuid4()
    user_multi_id = uuid4()
    biz_a_id = uuid4()
    biz_b_id = uuid4()
    loc_a_id = uuid4()
    loc_b_id = uuid4()
    pw_hash = hash_password("StafforaRlsTest#2026")

    try:
        # Setup two fictional businesses, users, locations, and multi-business user
        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))

                role_flags = (
                    await session.execute(
                        text(
                            "SELECT current_user, rolbypassrls, rolsuper "
                            "FROM pg_roles WHERE rolname = current_user"
                        )
                    )
                ).first()
                assert role_flags is not None
                assert role_flags[0] == "staffora_app"
                assert role_flags[1] is False  # NOBYPASSRLS verified
                assert role_flags[2] is False  # NOSUPERUSER verified

                admin_role_id = await session.scalar(
                    select(Role.id).where(Role.code == "business_admin")
                )
                mgr_role_id = await session.scalar(select(Role.id).where(Role.code == "manager"))
                emp_role_id = await session.scalar(select(Role.id).where(Role.code == "employee"))
                assert admin_role_id and mgr_role_id and emp_role_id

                for uid, email, name in [
                    (user_a_id, f"usera-{user_a_id.hex[:6]}@example.com", "User A"),
                    (user_b_id, f"userb-{user_b_id.hex[:6]}@example.com", "User B"),
                    (user_multi_id, f"multi-{user_multi_id.hex[:6]}@example.com", "Multi User"),
                ]:
                    await session.execute(
                        text(
                            "INSERT INTO users (id, email, full_name, password_hash, "
                            "is_platform_admin, is_active, status) "
                            "VALUES (:id, :email, :name, :pw, false, true, 'active')"
                        ),
                        {"id": uid, "email": email, "name": name, "pw": pw_hash},
                    )

                # Create Business A + User A (Business Admin) + Location A
                await session.execute(
                    text("SELECT set_config('app.current_user_id', :uid, true)"),
                    {"uid": str(user_a_id)},
                )
                await session.execute(
                    text(
                        "INSERT INTO businesses (id, name, slug, business_type, business_email, "
                        "address_line_1, postcode, country, timezone, status) "
                        "VALUES (:id, 'Biz A', :slug, 'Restaurant', 'a@example.com', "
                        "'1 High St', 'SW1A 1AA', 'GB', 'Europe/London', 'active')"
                    ),
                    {"id": biz_a_id, "slug": f"biz-a-{biz_a_id.hex[:6]}"},
                )
                await session.execute(
                    text("SELECT set_config('app.current_business_id', :bid, true)"),
                    {"bid": str(biz_a_id)},
                )
                await session.execute(
                    text(
                        "INSERT INTO user_business_memberships "
                        "(id, user_id, business_id, role_id, status) "
                        "VALUES (:id, :uid, :bid, :rid, 'active')"
                    ),
                    {
                        "id": uuid4(),
                        "uid": user_a_id,
                        "bid": biz_a_id,
                        "rid": admin_role_id,
                    },
                )
                await session.execute(
                    text(
                        "INSERT INTO user_business_memberships "
                        "(id, user_id, business_id, role_id, status) "
                        "VALUES (:id, :uid, :bid, :rid, 'active')"
                    ),
                    {
                        "id": uuid4(),
                        "uid": user_multi_id,
                        "bid": biz_a_id,
                        "rid": mgr_role_id,
                    },
                )
                await session.execute(
                    text(
                        "INSERT INTO business_locations "
                        "(id, business_id, name, address_line_1, city, postcode, is_active) "
                        "VALUES (:id, :bid, 'Loc A', '1 High St', 'London', 'SW1A 1AA', true)"
                    ),
                    {"id": loc_a_id, "bid": biz_a_id},
                )

                # Create Business B + User B (Business Admin) + Multi User (Employee) + Location B
                await session.execute(
                    text("SELECT set_config('app.current_user_id', :uid, true)"),
                    {"uid": str(user_b_id)},
                )
                await session.execute(
                    text(
                        "INSERT INTO businesses (id, name, slug, business_type, business_email, "
                        "address_line_1, postcode, country, timezone, status) "
                        "VALUES (:id, 'Biz B', :slug, 'Barbershop', 'b@example.com', "
                        "'2 Low St', 'E1 1AA', 'GB', 'Europe/London', 'active')"
                    ),
                    {"id": biz_b_id, "slug": f"biz-b-{biz_b_id.hex[:6]}"},
                )
                await session.execute(
                    text("SELECT set_config('app.current_business_id', :bid, true)"),
                    {"bid": str(biz_b_id)},
                )
                await session.execute(
                    text(
                        "INSERT INTO user_business_memberships "
                        "(id, user_id, business_id, role_id, status) "
                        "VALUES (:id, :uid, :bid, :rid, 'active')"
                    ),
                    {
                        "id": uuid4(),
                        "uid": user_b_id,
                        "bid": biz_b_id,
                        "rid": admin_role_id,
                    },
                )
                await session.execute(
                    text(
                        "INSERT INTO user_business_memberships "
                        "(id, user_id, business_id, role_id, status) "
                        "VALUES (:id, :uid, :bid, :rid, 'active')"
                    ),
                    {
                        "id": uuid4(),
                        "uid": user_multi_id,
                        "bid": biz_b_id,
                        "rid": emp_role_id,
                    },
                )
                await session.execute(
                    text(
                        "INSERT INTO business_locations "
                        "(id, business_id, name, address_line_1, city, postcode, is_active) "
                        "VALUES (:id, :bid, 'Loc B', '2 Low St', 'London', 'E1 1AA', true)"
                    ),
                    {"id": loc_b_id, "bid": biz_b_id},
                )

        # 7 & 9: Consecutive transaction on same pooled connection (pool_size=1) has NO context leak
        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                leaked_biz = await session.scalar(
                    text("SELECT NULLIF(current_setting('app.current_business_id', true), '')")
                )
                assert leaked_biz is None
                locs = (await session.execute(text("SELECT id FROM business_locations"))).all()
                assert locs == []

        # 1, 2, 3: Business A cannot read, update, or delete Business B records
        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                await session.execute(
                    text("SELECT set_config('app.current_user_id', :uid, true)"),
                    {"uid": str(user_a_id)},
                )
                await session.execute(
                    text("SELECT set_config('app.current_business_id', :bid, true)"),
                    {"bid": str(biz_a_id)},
                )

                visible_locs = (
                    (await session.execute(text("SELECT id FROM business_locations")))
                    .scalars()
                    .all()
                )
                assert visible_locs == [loc_a_id]

                upd = await session.execute(
                    text("UPDATE business_locations SET name = 'Hacked' WHERE id = :id"),
                    {"id": loc_b_id},
                )
                assert upd.rowcount == 0

                dele = await session.execute(
                    text("DELETE FROM business_locations WHERE id = :id"),
                    {"id": loc_b_id},
                )
                assert dele.rowcount == 0

        # 4 & 5: User A cannot insert into Business B or create own membership in Business B
        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                await session.execute(
                    text("SELECT set_config('app.current_user_id', :uid, true)"),
                    {"uid": str(user_a_id)},
                )
                await session.execute(
                    text("SELECT set_config('app.current_business_id', :bid, true)"),
                    {"bid": str(biz_a_id)},
                )

                with pytest.raises(SQLAlchemyError):
                    await session.execute(
                        text(
                            "INSERT INTO business_locations "
                            "(id, business_id, name, address_line_1, city, postcode, is_active) "
                            "VALUES (:id, :bid, 'Rogue', '9 Rd', 'London', 'E1 1AA', true)"
                        ),
                        {"id": uuid4(), "bid": biz_b_id},
                    )

        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                await session.execute(
                    text("SELECT set_config('app.current_user_id', :uid, true)"),
                    {"uid": str(user_a_id)},
                )
                await session.execute(
                    text("SELECT set_config('app.current_business_id', :bid, true)"),
                    {"bid": str(biz_a_id)},
                )
                emp_role_id = await session.scalar(select(Role.id).where(Role.code == "employee"))
                with pytest.raises(SQLAlchemyError):
                    await session.execute(
                        text(
                            "INSERT INTO user_business_memberships "
                            "(id, user_id, business_id, role_id, status) "
                            "VALUES (:id, :uid, :bid, :rid, 'active')"
                        ),
                        {
                            "id": uuid4(),
                            "uid": user_a_id,
                            "bid": biz_b_id,
                            "rid": emp_role_id,
                        },
                    )

        # 6 & 8: Verify API switching & self-role modification rejection against live Postgres
        settings = Settings(
            app_env="test",
            database_url=PG_URL,
            jwt_secret_key="test-secret-key-at-least-32-bytes-long",
            cookie_secure=False,
        )
        app = create_app(settings)

        async def _override_pg_db() -> AsyncIterator[AsyncSession]:
            async with factory() as sess:
                async with sess.begin():
                    await sess.execute(text("SET LOCAL ROLE staffora_app;"))
                    yield sess

        app.dependency_overrides[get_db] = _override_pg_db
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as ac:
            # Login as User A
            email_a = f"usera-{user_a_id.hex[:6]}@example.com"
            login_a = await ac.post(
                "/api/v1/auth/login",
                json={"email": email_a, "password": "StafforaRlsTest#2026"},
            )
            assert login_a.status_code == 200
            token_a = login_a.json()["access_token"]
            ac.cookies.clear()

            # 8: User A cannot switch to Business B
            sw_b = await ac.post(
                f"/api/v1/businesses/{biz_b_id}/switch",
                headers={"Authorization": f"Bearer {token_a}"},
            )
            assert sw_b.status_code == 403

            # 6: User A cannot modify own membership role
            memberships = (
                await ac.get(
                    f"/api/v1/businesses/{biz_a_id}/memberships",
                    headers={"Authorization": f"Bearer {token_a}"},
                )
            ).json()
            own_membership = next(m for m in memberships if m["user_id"] == str(user_a_id))
            self_mod = await ac.patch(
                f"/api/v1/businesses/{biz_a_id}/memberships/{own_membership['id']}/role",
                headers={"Authorization": f"Bearer {token_a}"},
                json={"role_code": "manager"},
            )
            assert self_mod.status_code == 403

        # Phase 3 RLS verification across employees and compliance_reminders
        emp_a_id = uuid4()
        emp_b_id = uuid4()
        rem_b_id = uuid4()
        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                await session.execute(
                    text("SELECT set_config('app.current_business_id', :bid, true)"),
                    {"bid": str(biz_a_id)},
                )
                await session.execute(
                    text(
                        "INSERT INTO employees (id, business_id, employee_code, first_name, "
                        "last_name, email, address_line_1, city, postcode, country, "
                        "emergency_contact_name, emergency_contact_relationship, "
                        "emergency_contact_phone, status) VALUES "
                        "(:id, :bid, :code, 'Emp', 'A', 'ea@example.com', '1 St', 'London', "
                        "'SW1A 1AA', 'GB', 'Kin A', 'Parent', '07700900001', 'active')"
                    ),
                    {"id": emp_a_id, "bid": biz_a_id, "code": f"EMP-{emp_a_id.hex[:8]}"},
                )

        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                await session.execute(
                    text("SELECT set_config('app.current_business_id', :bid, true)"),
                    {"bid": str(biz_b_id)},
                )
                await session.execute(
                    text(
                        "INSERT INTO employees (id, business_id, employee_code, first_name, "
                        "last_name, email, address_line_1, city, postcode, country, "
                        "emergency_contact_name, emergency_contact_relationship, "
                        "emergency_contact_phone, status) VALUES "
                        "(:id, :bid, :code, 'Emp', 'B', 'eb@example.com', '2 St', 'London', "
                        "'E1 1AA', 'GB', 'Kin B', 'Parent', '07700900002', 'active')"
                    ),
                    {"id": emp_b_id, "bid": biz_b_id, "code": f"EMP-{emp_b_id.hex[:8]}"},
                )
                await session.execute(
                    text(
                        "INSERT INTO compliance_reminders "
                        "(id, business_id, employee_id, title, reminder_type, due_date, "
                        "priority, status) VALUES "
                        "(:id, :bid, :eid, 'Biz B Reminder', 'visa_expiry', '2026-12-31', "
                        "'high', 'pending')"
                    ),
                    {"id": rem_b_id, "bid": biz_b_id, "eid": emp_b_id},
                )

        # Missing tenant context exposes 0 rows on Phase 3 tables
        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                assert (await session.execute(text("SELECT id FROM employees"))).all() == []
                assert (
                    await session.execute(text("SELECT id FROM compliance_reminders"))
                ).all() == []

        # Business A cannot read Business B employees or modify Business B reminders
        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                await session.execute(
                    text("SELECT set_config('app.current_business_id', :bid, true)"),
                    {"bid": str(biz_a_id)},
                )
                vis_emps = (await session.execute(text("SELECT id FROM employees"))).scalars().all()
                assert vis_emps == [emp_a_id]
                upd_rem = await session.execute(
                    text("UPDATE compliance_reminders SET status = 'dismissed' WHERE id = :id"),
                    {"id": rem_b_id},
                )
                assert upd_rem.rowcount == 0

        # Phase 4 RLS verification on shifts & attendance_sessions
        shift_b_id = uuid4()
        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                await session.execute(
                    text("SELECT set_config('app.current_business_id', :bid, true)"),
                    {"bid": str(biz_b_id)},
                )
                await session.execute(
                    text(
                        "INSERT INTO shifts (id, business_id, employee_id, shift_type, "
                        "role_label, starts_at, ends_at, break_minutes, status, "
                        "created_by_user_id) VALUES "
                        "(:id, :bid, :eid, 'regular', 'Chef', '2026-12-10T09:00:00Z', "
                        "'2026-12-10T17:00:00Z', 30, 'published', :uid)"
                    ),
                    {"id": shift_b_id, "bid": biz_b_id, "eid": emp_b_id, "uid": user_b_id},
                )

        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                assert (await session.execute(text("SELECT id FROM shifts"))).all() == []
                assert (
                    await session.execute(text("SELECT id FROM attendance_sessions"))
                ).all() == []
                assert (await session.execute(text("SELECT id FROM leave_requests"))).all() == []

        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                await session.execute(
                    text("SELECT set_config('app.current_business_id', :bid, true)"),
                    {"bid": str(biz_a_id)},
                )
                assert (await session.execute(text("SELECT id FROM shifts"))).all() == []

        # Phase 5: Billing & Notification RLS isolation under staffora_app
        notif_b_id = uuid4()
        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                await session.execute(
                    text("SELECT set_config('app.current_business_id', :bid, true)"),
                    {"bid": str(biz_b_id)},
                )
                await session.execute(
                    text(
                        "INSERT INTO billing_customers "
                        "(id, business_id, stripe_customer_id, billing_email) "
                        "VALUES (:id, :bid, :cid, 'b@example.com')"
                    ),
                    {"id": uuid4(), "bid": biz_b_id, "cid": f"cus_rls_{biz_b_id.hex[:8]}"},
                )
                await session.execute(
                    text(
                        "INSERT INTO notifications "
                        "(id, business_id, recipient_user_id, notification_type, category, "
                        "title, message) "
                        "VALUES (:id, :bid, :uid, 'shift.published', 'workforce', "
                        "'Shift Published', 'Your shift is live')"
                    ),
                    {"id": notif_b_id, "bid": biz_b_id, "uid": user_b_id},
                )

        # Fail-closed without tenant context & cross-tenant isolation from Business A
        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                for tbl in (
                    "billing_customers",
                    "business_subscriptions",
                    "notifications",
                    "notification_preferences",
                    "notification_outbox",
                    "notification_deliveries",
                ):
                    assert (await session.execute(text(f"SELECT id FROM {tbl}"))).all() == []

        async with factory() as session:
            async with session.begin():
                await session.execute(text("SET LOCAL ROLE staffora_app;"))
                await session.execute(
                    text("SELECT set_config('app.current_business_id', :bid, true)"),
                    {"bid": str(biz_a_id)},
                )
                assert (await session.execute(text("SELECT id FROM billing_customers"))).all() == []
                assert (await session.execute(text("SELECT id FROM notifications"))).all() == []
    finally:
        # Clean up fictional test rows as table owner
        async with factory() as session:
            async with session.begin():
                await session.execute(
                    text("DELETE FROM notifications WHERE business_id IN (:ba, :bb)"),
                    {"ba": biz_a_id, "bb": biz_b_id},
                )
                await session.execute(
                    text("DELETE FROM billing_customers WHERE business_id IN (:ba, :bb)"),
                    {"ba": biz_a_id, "bb": biz_b_id},
                )
                await session.execute(
                    text("DELETE FROM shifts WHERE business_id IN (:ba, :bb)"),
                    {"ba": biz_a_id, "bb": biz_b_id},
                )
                await session.execute(
                    text("DELETE FROM compliance_reminders WHERE business_id IN (:ba, :bb)"),
                    {"ba": biz_a_id, "bb": biz_b_id},
                )
                await session.execute(
                    text("DELETE FROM employees WHERE business_id IN (:ba, :bb)"),
                    {"ba": biz_a_id, "bb": biz_b_id},
                )
                await session.execute(
                    text("DELETE FROM audit_logs WHERE actor_user_id IN (:ua, :ub, :um)"),
                    {"ua": user_a_id, "ub": user_b_id, "um": user_multi_id},
                )
                await session.execute(
                    text("DELETE FROM refresh_tokens WHERE user_id IN (:ua, :ub, :um)"),
                    {"ua": user_a_id, "ub": user_b_id, "um": user_multi_id},
                )
                await session.execute(
                    text("DELETE FROM user_sessions WHERE user_id IN (:ua, :ub, :um)"),
                    {"ua": user_a_id, "ub": user_b_id, "um": user_multi_id},
                )
                await session.execute(
                    text("DELETE FROM business_locations WHERE id IN (:la, :lb)"),
                    {"la": loc_a_id, "lb": loc_b_id},
                )
                await session.execute(
                    text("DELETE FROM user_business_memberships WHERE business_id IN (:ba, :bb)"),
                    {"ba": biz_a_id, "bb": biz_b_id},
                )
                await session.execute(
                    text("DELETE FROM businesses WHERE id IN (:ba, :bb)"),
                    {"ba": biz_a_id, "bb": biz_b_id},
                )
                await session.execute(
                    text("DELETE FROM users WHERE id IN (:ua, :ub, :um)"),
                    {"ua": user_a_id, "ub": user_b_id, "um": user_multi_id},
                )
