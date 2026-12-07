"""Idempotent non-production demo seed script using strictly fictional UK SMB data.

Run from `backend/`:
    uv run python ../infrastructure/scripts/seed_demo.py
"""

import asyncio
import os
import sys
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import UUID

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

if os.getenv("APP_ENV", "development") == "production" and not (
    "--allow-production" in sys.argv
    or os.getenv("ALLOW_DEMO_SEED_IN_PRODUCTION", "").lower() == "true"
):
    print(
        "Refusing to run demo seed script in production without --allow-production "
        "or ALLOW_DEMO_SEED_IN_PRODUCTION=true.",
        file=sys.stderr,
    )
    sys.exit(1)

from sqlalchemy import select, text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.database.session import close_db_engine, get_session_factory, init_db_engine  # noqa: E402
from app.modules.attendance.models import AttendanceBreak, AttendanceSession  # noqa: E402
from app.modules.auth.models import User  # noqa: E402
from app.modules.billing.models import (  # noqa: E402
    BillingCustomer,
    BillingInvoice,
    BusinessSubscription,
)
from app.modules.billing.service import ensure_plans_seeded  # noqa: E402
from app.modules.businesses.models import (  # noqa: E402
    Business,
    BusinessLocation,
    UserBusinessMembership,
)
from app.modules.compliance.models import (  # noqa: E402
    EmployeeRightToWorkRecord,
    EmployeeVisaRecord,
)
from app.modules.contracts.models import EmployeeContract, EmployeeContractVersion  # noqa: E402
from app.modules.documents.models import EmployeeDocument, EmployeeDocumentVersion  # noqa: E402
from app.modules.documents.storage import LocalPrivateStorage, build_storage_key  # noqa: E402
from app.modules.employees.models import Employee, EmployeeEmploymentDetails  # noqa: E402
from app.modules.leave_management.models import (  # noqa: E402
    EmployeeLeaveBalance,
    LeaveRequest,
    LeaveType,
)
from app.modules.notifications.models import Notification  # noqa: E402
from app.modules.rbac.models import Role  # noqa: E402
from app.modules.rbac.service import ensure_rbac_seeded  # noqa: E402
from app.modules.reminders.models import ComplianceReminder  # noqa: E402
from app.modules.scheduling.models import Shift, WorkforceSettings  # noqa: E402

DEMO_PASSWORD = os.getenv("DEMO_USER_PASSWORD", "StafforaDemo#2026")


async def _set_rls_tenant(db: AsyncSession, business_id: UUID) -> None:
    bind = db.get_bind()
    if bind is not None and bind.dialect.name == "postgresql":
        await db.execute(
            text("SELECT set_config('app.current_business_id', :bid, true)"),
            {"bid": str(business_id)},
        )


async def _get_or_create_user(
    db: AsyncSession, *, full_name: str, email: str, is_platform_admin: bool = False
) -> User:
    user = await db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            full_name=full_name,
            email=email,
            password_hash=hash_password(DEMO_PASSWORD),
            status="active",
            is_platform_admin=is_platform_admin,
        )
        db.add(user)
        await db.flush()
    else:
        user.password_hash = hash_password(DEMO_PASSWORD)
        user.status = "active"
    return user


async def _get_or_create_business(
    db: AsyncSession,
    *,
    slug: str,
    name: str,
    business_type: str,
    email: str,
    address_line_1: str,
    postcode: str,
) -> Business:
    biz = await db.scalar(select(Business).where(Business.slug == slug))
    if biz is None:
        biz = Business(
            name=name,
            slug=slug,
            business_type=business_type,
            business_email=email,
            address_line_1=address_line_1,
            city="London",
            postcode=postcode,
            country="GB",
            timezone="Europe/London",
            status="active",
        )
        db.add(biz)
        await db.flush()
    return biz


async def _ensure_membership(
    db: AsyncSession, *, user_id: UUID, business_id: UUID, role_id: UUID
) -> None:
    await _set_rls_tenant(db, business_id)
    mem = await db.scalar(
        select(UserBusinessMembership).where(
            UserBusinessMembership.user_id == user_id,
            UserBusinessMembership.business_id == business_id,
        )
    )
    if mem is None:
        db.add(
            UserBusinessMembership(
                user_id=user_id,
                business_id=business_id,
                role_id=role_id,
                status="active",
            )
        )
    else:
        mem.role_id = role_id
        mem.status = "active"


async def main() -> None:
    settings = get_settings()
    if settings.app_env == "production":
        raise RuntimeError("Refusing to seed demo data in production.")

    init_db_engine(settings)
    factory = get_session_factory()
    storage = LocalPrivateStorage()
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    now_utc = datetime.now(UTC)

    async with factory() as db:
        async with db.begin():
            await ensure_rbac_seeded(db)
            plans = await ensure_plans_seeded(db)
            growth_plan = next((p for p in plans if p.code == "growth_test"), plans[0])
            starter_plan = next((p for p in plans if p.code == "starter_test"), plans[0])

            roles = {r.code: r for r in (await db.scalars(select(Role))).all()}
            superadmin = await _get_or_create_user(
                db,
                full_name="Platform Super Admin",
                email="superadmin@staffora.example.com",
                is_platform_admin=True,
            )
            _ = superadmin
            owner = await _get_or_create_user(
                db, full_name="Tariq Mahmood", email="owner@camdengrill.example.com"
            )
            manager = await _get_or_create_user(
                db, full_name="Maya Patel", email="manager@camdengrill.example.com"
            )
            staff = await _get_or_create_user(
                db, full_name="Samira Khan", email="staff@camdengrill.example.com"
            )

            camden = await _get_or_create_business(
                db,
                slug="camden-grill-demo",
                name="Camden Grill",
                business_type="Restaurant",
                email="hello@camdengrill.example.com",
                address_line_1="44 Camden High St",
                postcode="NW1 0JH",
            )
            mayfair = await _get_or_create_business(
                db,
                slug="mayfair-cuts-demo",
                name="Mayfair Cuts & Style",
                business_type="Hair Salon",
                email="studio@mayfaircuts.example.com",
                address_line_1="18 South Molton St",
                postcode="W1K 5QT",
            )

            await _ensure_membership(
                db, user_id=owner.id, business_id=camden.id, role_id=roles["business_admin"].id
            )
            await _ensure_membership(
                db, user_id=manager.id, business_id=camden.id, role_id=roles["manager"].id
            )
            await _ensure_membership(
                db, user_id=staff.id, business_id=camden.id, role_id=roles["employee"].id
            )
            await _ensure_membership(
                db, user_id=owner.id, business_id=mayfair.id, role_id=roles["business_admin"].id
            )

            # Seed Camden Grill tenant data under RLS
            await _set_rls_tenant(db, camden.id)
            loc_camden = await db.scalar(
                select(BusinessLocation).where(
                    BusinessLocation.business_id == camden.id,
                    BusinessLocation.name == "Camden High St",
                )
            )
            if loc_camden is None:
                loc_camden = BusinessLocation(
                    business_id=camden.id,
                    name="Camden High St",
                    address_line_1="44 Camden High St",
                    city="London",
                    postcode="NW1 0JH",
                    is_active=True,
                )
                db.add(loc_camden)
                db.add(
                    BusinessLocation(
                        business_id=camden.id,
                        name="Soho Kitchen",
                        address_line_1="12 Brewer St",
                        city="London",
                        postcode="W1F 0SH",
                        is_active=True,
                    )
                )
                await db.flush()

            wf = await db.scalar(
                select(WorkforceSettings).where(WorkforceSettings.business_id == camden.id)
            )
            if wf is None:
                db.add(WorkforceSettings(business_id=camden.id, default_timezone="Europe/London"))

            existing_emps = (
                await db.scalars(select(Employee).where(Employee.business_id == camden.id))
            ).all()
            if not existing_emps:
                emp_specs = [
                    ("EMP-CG-001", "Maya", "Patel", "manager@camdengrill.example.com", manager.id, "Head Chef", "Kitchen", Decimal("38000.00")),
                    ("EMP-CG-002", "Samira", "Khan", "staff@camdengrill.example.com", staff.id, "Front of House Server", "Floor", Decimal("24500.00")),
                    ("EMP-CG-003", "Lucas", "Silva", "lucas.silva@camdengrill.example.com", None, "Sous Chef", "Kitchen", Decimal("31000.00")),
                    ("EMP-CG-004", "Chloe", "Bennett", "chloe.bennett@camdengrill.example.com", None, "Barista", "Floor", Decimal("23500.00")),
                    ("EMP-CG-005", "Arjun", "Nair", "arjun.nair@camdengrill.example.com", None, "Kitchen Porter", "Kitchen", Decimal("22800.00")),
                ]
                created_emps: list[Employee] = []
                for code, fn, ln, em, uid, title, dept, sal in emp_specs:
                    emp = Employee(
                        business_id=camden.id,
                        employee_code=code,
                        first_name=fn,
                        last_name=ln,
                        email=em,
                        phone="07700900100",
                        address_line_1="10 Demo Street",
                        city="London",
                        postcode="NW1 0JH",
                        country="GB",
                        emergency_contact_name="Demo Contact",
                        emergency_contact_relationship="Sibling",
                        emergency_contact_phone="07700900999",
                        user_id=uid,
                        location_id=loc_camden.id,
                        status="active",
                    )
                    db.add(emp)
                    await db.flush()
                    db.add(
                        EmployeeEmploymentDetails(
                            business_id=camden.id,
                            employee_id=emp.id,
                            job_title=title,
                            department=dept,
                            employment_type="full_time",
                            start_date=today - timedelta(days=240),
                            pay_amount=sal,
                            pay_frequency="annual",
                            working_hours_per_week=Decimal("40.00"),
                            employment_status="active",
                        )
                    )
                    created_emps.append(emp)

                maya_e, samira_e, lucas_e, chloe_e, arjun_e = created_emps

                # Compliance mix: valid, expiring visa (18d), expired RTW, missing RTW
                db.add(
                    EmployeeRightToWorkRecord(
                        business_id=camden.id,
                        employee_id=maya_e.id,
                        check_method="manual_document_check",
                        outcome="recorded_satisfactory",
                        check_date=today - timedelta(days=120),
                        expiry_date=today + timedelta(days=900),
                        notes="Verified UK passport (fictional demo).",
                        checked_by_user_id=owner.id,
                    )
                )
                db.add(
                    EmployeeRightToWorkRecord(
                        business_id=camden.id,
                        employee_id=samira_e.id,
                        check_method="online_check",
                        outcome="recorded_satisfactory",
                        check_date=today - timedelta(days=90),
                        expiry_date=today + timedelta(days=365),
                        checked_by_user_id=owner.id,
                    )
                )
                db.add(
                    EmployeeVisaRecord(
                        business_id=camden.id,
                        employee_id=lucas_e.id,
                        permission_category="skilled_worker",
                        visa_type="Skilled Worker Visa",
                        issue_date=today - timedelta(days=340),
                        expiry_date=today + timedelta(days=18),
                        status="active",
                        notes="Max 48h/week; sponsor renewal required.",
                    )
                )
                db.add(
                    EmployeeRightToWorkRecord(
                        business_id=camden.id,
                        employee_id=chloe_e.id,
                        check_method="online_check",
                        outcome="further_review_required",
                        check_date=today - timedelta(days=400),
                        expiry_date=today - timedelta(days=5),
                        notes="Follow-up RTW check overdue.",
                        checked_by_user_id=owner.id,
                    )
                )
                # arjun_e intentionally left with missing RTW to demonstrate gap detection!

                # Reminders
                db.add(
                    ComplianceReminder(
                        business_id=camden.id,
                        employee_id=lucas_e.id,
                        title="Renew Skilled Worker Visa (Lucas Silva)",
                        reminder_type="visa_expiry",
                        due_date=today + timedelta(days=18),
                        priority="high",
                        status="pending",
                        assigned_to_user_id=owner.id,
                    )
                )
                db.add(
                    ComplianceReminder(
                        business_id=camden.id,
                        employee_id=chloe_e.id,
                        title="Overdue Right-to-Work Re-check (Chloe Bennett)",
                        reminder_type="right_to_work_follow_up",
                        due_date=today - timedelta(days=5),
                        priority="urgent",
                        status="pending",
                        assigned_to_user_id=manager.id,
                    )
                )

                # Contract + Sample Synthetic PDF Document
                contract = EmployeeContract(
                    business_id=camden.id,
                    employee_id=samira_e.id,
                    title="Permanent Front-of-House Contract",
                    contract_type="permanent",
                    contract_reference="CNT-DEMO-001",
                    start_date=today - timedelta(days=240),
                    status="active",
                    current_version=1,
                    created_by_user_id=owner.id,
                )
                db.add(contract)
                await db.flush()
                db.add(
                    EmployeeContractVersion(
                        business_id=camden.id,
                        contract_id=contract.id,
                        version_number=1,
                        notes="40 hours/week, GBP 24,500/year, 28 days UK annual leave.",
                        created_by_user_id=owner.id,
                    )
                )

                sample_pdf = b"%PDF-1.4\n% Staffora Fictional Demo Document\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
                storage_key = build_storage_key(camden.id, samira_e.id, "sample_contract.pdf")
                storage.put_object(storage_key, sample_pdf, content_type="application/pdf")
                doc = EmployeeDocument(
                    business_id=camden.id,
                    employee_id=samira_e.id,
                    title="Signed Offer Letter (Demo)",
                    category="employment_contract",
                    original_filename="sample_contract.pdf",
                    storage_key=storage_key,
                    mime_type="application/pdf",
                    file_size_bytes=len(sample_pdf),
                    sha256_checksum="0" * 64,
                    status="active",
                    current_version=1,
                    uploaded_by_user_id=owner.id,
                )
                db.add(doc)
                await db.flush()
                db.add(
                    EmployeeDocumentVersion(
                        business_id=camden.id,
                        document_id=doc.id,
                        version_number=1,
                        original_filename="sample_contract.pdf",
                        storage_key=storage_key,
                        mime_type="application/pdf",
                        file_size_bytes=len(sample_pdf),
                        sha256_checksum="0" * 64,
                        uploaded_by_user_id=owner.id,
                    )
                )

                # Current week shifts (published + draft)
                for offset, emp_obj, role_lbl, st in [
                    (0, samira_e, "Floor Server", "published"),
                    (1, samira_e, "Evening Server", "draft"),
                    (0, maya_e, "Head Chef", "published"),
                    (2, lucas_e, "Sous Chef", "published"),
                    (3, chloe_e, "Morning Barista", "draft"),
                ]:
                    s_dt = datetime(
                        monday.year, monday.month, monday.day, 9, 0, tzinfo=UTC
                    ) + timedelta(days=offset)
                    db.add(
                        Shift(
                            business_id=camden.id,
                            location_id=loc_camden.id,
                            employee_id=emp_obj.id,
                            shift_type="regular",
                            role_label=role_lbl,
                            starts_at=s_dt,
                            ends_at=s_dt + timedelta(hours=8),
                            break_minutes=30,
                            status=st,
                            created_by_user_id=manager.id,
                            published_at=now_utc if st == "published" else None,
                        )
                    )

                # Attendance sessions (yesterday completed + today active)
                yest = now_utc - timedelta(days=1)
                sess_done = AttendanceSession(
                    business_id=camden.id,
                    employee_id=samira_e.id,
                    clock_in_at=yest.replace(hour=9, minute=14, second=0, microsecond=0),
                    clock_out_at=yest.replace(hour=17, minute=5, second=0, microsecond=0),
                    original_clock_in_at=yest.replace(hour=9, minute=14, second=0, microsecond=0),
                    original_clock_out_at=yest.replace(hour=17, minute=5, second=0, microsecond=0),
                    status="late",
                )
                db.add(sess_done)
                await db.flush()
                db.add(
                    AttendanceBreak(
                        business_id=camden.id,
                        attendance_session_id=sess_done.id,
                        started_at=yest.replace(hour=13, minute=0, second=0, microsecond=0),
                        ended_at=yest.replace(hour=13, minute=30, second=0, microsecond=0),
                        original_started_at=yest.replace(
                            hour=13, minute=0, second=0, microsecond=0
                        ),
                        original_ended_at=yest.replace(
                            hour=13, minute=30, second=0, microsecond=0
                        ),
                        is_paid=False,
                    )
                )

                # Leave types, balances & requests
                lt_annual = LeaveType(
                    business_id=camden.id,
                    code="annual",
                    name="Annual Leave",
                    is_paid=True,
                    deducts_balance=True,
                    is_active=True,
                )
                lt_sick = LeaveType(
                    business_id=camden.id,
                    code="sick",
                    name="Sick Leave",
                    is_paid=True,
                    deducts_balance=False,
                    is_active=True,
                )
                db.add_all([lt_annual, lt_sick])
                await db.flush()

                db.add(
                    EmployeeLeaveBalance(
                        business_id=camden.id,
                        employee_id=samira_e.id,
                        leave_type_id=lt_annual.id,
                        leave_year=today.year,
                        unit="days",
                        entitled_amount=Decimal("28.00"),
                        carried_over_amount=Decimal("0.00"),
                        used_amount=Decimal("3.00"),
                    )
                )
                db.add(
                    LeaveRequest(
                        business_id=camden.id,
                        employee_id=samira_e.id,
                        leave_type_id=lt_annual.id,
                        start_date=today + timedelta(days=14),
                        end_date=today + timedelta(days=15),
                        total_days=Decimal("2.00"),
                        reason="Family weekend",
                        status="pending",
                    )
                )
                db.add(
                    LeaveRequest(
                        business_id=camden.id,
                        employee_id=lucas_e.id,
                        leave_type_id=lt_annual.id,
                        start_date=today + timedelta(days=25),
                        end_date=today + timedelta(days=27),
                        total_days=Decimal("3.00"),
                        reason="Annual break",
                        status="approved",
                        reviewed_by_user_id=owner.id,
                        reviewed_at=now_utc,
                    )
                )

                # Billing & Invoices
                cus = BillingCustomer(
                    business_id=camden.id,
                    stripe_customer_id="cus_demo_camden_001",
                    billing_email="owner@camdengrill.example.com",
                )
                db.add(cus)
                await db.flush()
                sub = BusinessSubscription(
                    business_id=camden.id,
                    plan_id=growth_plan.id,
                    billing_customer_id=cus.id,
                    stripe_subscription_id="sub_demo_camden_001",
                    status="active",
                    billing_interval="monthly",
                    current_period_start=now_utc - timedelta(days=10),
                    current_period_end=now_utc + timedelta(days=20),
                )
                db.add(sub)
                await db.flush()
                db.add(
                    BillingInvoice(
                        business_id=camden.id,
                        subscription_id=sub.id,
                        stripe_invoice_id="in_demo_camden_001",
                        invoice_number="INV-DEMO-001",
                        status="paid",
                        amount_due_pence=2900,
                        amount_paid_pence=2900,
                        currency="GBP",
                        paid_at=now_utc - timedelta(days=10),
                    )
                )

                # Notifications
                db.add_all(
                    [
                        Notification(
                            business_id=camden.id,
                            recipient_user_id=owner.id,
                            notification_type="compliance.reminder_created",
                            category="compliance",
                            title="Visa Expiring in 18 Days",
                            message="Lucas Silva's Skilled Worker Visa expires soon. Review in Compliance.",
                            related_entity_type="compliance_reminder",
                        ),
                        Notification(
                            business_id=camden.id,
                            recipient_user_id=manager.id,
                            notification_type="leave.requested",
                            category="workforce",
                            title="New Leave Request Pending",
                            message="Samira Khan requested 2 days Annual Leave.",
                            related_entity_type="leave_request",
                        ),
                        Notification(
                            business_id=camden.id,
                            recipient_user_id=staff.id,
                            notification_type="shift.published",
                            category="workforce",
                            title="New Shift Published",
                            message="Your Floor Server shift at Camden High St is published.",
                            related_entity_type="shift",
                        ),
                    ]
                )

            # Seed second business (Mayfair Cuts & Style) for multi-tenant switching demo
            await _set_rls_tenant(db, mayfair.id)
            if not (
                await db.scalar(
                    select(BusinessSubscription).where(
                        BusinessSubscription.business_id == mayfair.id
                    )
                )
            ):
                db.add(
                    BusinessSubscription(
                        business_id=mayfair.id,
                        plan_id=starter_plan.id,
                        status="trialing",
                        billing_interval="monthly",
                        current_period_start=now_utc,
                        current_period_end=now_utc + timedelta(days=14),
                    )
                )
            if not (
                await db.scalar(select(Employee).where(Employee.business_id == mayfair.id))
            ):
                db.add(
                    Employee(
                        business_id=mayfair.id,
                        employee_code="EMP-MC-001",
                        first_name="Elena",
                        last_name="Rossi",
                        email="elena.rossi@mayfaircuts.example.com",
                        address_line_1="18 South Molton St",
                        city="London",
                        postcode="W1K 5QT",
                        country="GB",
                        emergency_contact_name="Marco Rossi",
                        emergency_contact_relationship="Spouse",
                        emergency_contact_phone="07700900444",
                        status="active",
                    )
                )

    await close_db_engine()
    print("Demo data seeded successfully.")
    print("Super Admin (Platform):   superadmin@staffora.example.com / " + DEMO_PASSWORD)
    print("Owner (Business Admin):   owner@camdengrill.example.com   / " + DEMO_PASSWORD)
    print("Manager (Head Chef):      manager@camdengrill.example.com / " + DEMO_PASSWORD)
    print("Employee (Server):        staff@camdengrill.example.com   / " + DEMO_PASSWORD)


if __name__ == "__main__":
    asyncio.run(main())
