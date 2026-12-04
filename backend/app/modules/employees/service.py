"""Employee management, lifecycle transitions, employment details, and salary RBAC."""

from uuid import UUID, uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext
from app.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.modules.audit.service import record_audit_event
from app.modules.businesses.models import BusinessLocation, UserBusinessMembership
from app.modules.employees.models import (
    Employee,
    EmployeeEmploymentDetails,
    EmployeeEmploymentHistory,
)
from app.modules.employees.schemas import (
    EmployeeCreate,
    EmployeeResponse,
    EmployeeUpdate,
    EmploymentDetailsResponse,
    EmploymentDetailsUpsert,
    EmploymentHistoryResponse,
    PaginatedEmployeesResponse,
)

_ALLOWED_STATUS_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"active", "archived"},
    "active": {"on_leave", "suspended", "terminated"},
    "on_leave": {"active", "suspended", "terminated"},
    "suspended": {"active", "terminated"},
    "terminated": {"archived"},
    "archived": set(),
}


def _generate_employee_code() -> str:
    return f"EMP-{uuid4().hex[:8].upper()}"


def _to_employee_response(
    emp: Employee,
    details: EmployeeEmploymentDetails | None = None,
) -> EmployeeResponse:
    return EmployeeResponse(
        id=emp.id,
        business_id=emp.business_id,
        employee_code=emp.employee_code,
        first_name=emp.first_name,
        last_name=emp.last_name,
        preferred_name=emp.preferred_name,
        email=emp.email,
        phone=emp.phone,
        date_of_birth=emp.date_of_birth,
        address_line_1=emp.address_line_1,
        address_line_2=emp.address_line_2,
        city=emp.city,
        postcode=emp.postcode,
        country=emp.country,
        emergency_contact_name=emp.emergency_contact_name,
        emergency_contact_relationship=emp.emergency_contact_relationship,
        emergency_contact_phone=emp.emergency_contact_phone,
        emergency_contact_email=emp.emergency_contact_email,
        user_id=emp.user_id,
        location_id=emp.location_id,
        manager_employee_id=emp.manager_employee_id,
        status=emp.status,
        job_title=details.job_title if details else None,
        department=details.department if details else None,
        created_at=emp.created_at,
        updated_at=emp.updated_at,
    )


async def _validate_employee_links(
    db: AsyncSession,
    *,
    business_id: UUID,
    user_id: UUID | None,
    location_id: UUID | None,
    manager_employee_id: UUID | None,
    self_employee_id: UUID | None = None,
) -> None:
    if user_id is not None:
        membership = await db.scalar(
            select(UserBusinessMembership).where(
                UserBusinessMembership.business_id == business_id,
                UserBusinessMembership.user_id == user_id,
                UserBusinessMembership.status == "active",
            )
        )
        if membership is None:
            raise ValidationError(
                "Linked user account must have an active membership in this business."
            )

    if location_id is not None:
        loc = await db.scalar(
            select(BusinessLocation).where(
                BusinessLocation.id == location_id,
                BusinessLocation.business_id == business_id,
            )
        )
        if loc is None:
            raise ValidationError("Assigned location does not belong to this business.")

    if manager_employee_id is not None:
        if self_employee_id is not None and manager_employee_id == self_employee_id:
            raise ValidationError("An employee cannot be their own manager.")
        mgr = await db.scalar(
            select(Employee).where(
                Employee.id == manager_employee_id,
                Employee.business_id == business_id,
            )
        )
        if mgr is None:
            raise ValidationError("Assigned manager does not belong to this business.")


async def get_employee_in_tenant(
    db: AsyncSession, *, business_id: UUID, employee_id: UUID
) -> Employee:
    emp = await db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.business_id == business_id,
        )
    )
    if emp is None:
        raise NotFoundError("Employee record not found.")
    return emp


async def create_employee(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: EmployeeCreate,
    ip_hash: str | None = None,
) -> EmployeeResponse:
    from app.modules.billing.entitlements import enforce_employee_limit

    await enforce_employee_limit(db, business_id=tenant.business.id)
    await _validate_employee_links(
        db,
        business_id=tenant.business.id,
        user_id=payload.user_id,
        location_id=payload.location_id,
        manager_employee_id=payload.manager_employee_id,
    )

    emp = Employee(
        business_id=tenant.business.id,
        employee_code=_generate_employee_code(),
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        preferred_name=payload.preferred_name.strip() if payload.preferred_name else None,
        email=payload.email.strip().lower(),
        phone=payload.phone.strip() if payload.phone else None,
        date_of_birth=payload.date_of_birth,
        address_line_1=payload.address_line_1.strip(),
        address_line_2=payload.address_line_2.strip() if payload.address_line_2 else None,
        city=payload.city.strip(),
        postcode=payload.postcode.strip().upper(),
        country=payload.country,
        emergency_contact_name=payload.emergency_contact_name.strip(),
        emergency_contact_relationship=payload.emergency_contact_relationship.strip(),
        emergency_contact_phone=payload.emergency_contact_phone.strip(),
        emergency_contact_email=(
            payload.emergency_contact_email.strip().lower()
            if payload.emergency_contact_email
            else None
        ),
        user_id=payload.user_id,
        location_id=payload.location_id,
        manager_employee_id=payload.manager_employee_id,
        status=payload.status,
    )
    db.add(emp)
    await db.flush()

    await record_audit_event(
        db,
        action="employee.created",
        entity_type="employee",
        entity_id=emp.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_code": emp.employee_code, "status": emp.status},
    )
    return _to_employee_response(emp)


async def list_employees(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    search: str | None = None,
    status: str | None = None,
    location_id: UUID | None = None,
    department: str | None = None,
    sort_by: str = "last_name",
    sort_dir: str = "asc",
    page: int = 1,
    page_size: int = 20,
) -> PaginatedEmployeesResponse:
    base_stmt = (
        select(Employee, EmployeeEmploymentDetails)
        .outerjoin(
            EmployeeEmploymentDetails,
            EmployeeEmploymentDetails.employee_id == Employee.id,
        )
        .where(Employee.business_id == tenant.business.id)
    )

    if search and search.strip():
        term = f"%{search.strip()}%"
        base_stmt = base_stmt.where(
            or_(
                Employee.first_name.ilike(term),
                Employee.last_name.ilike(term),
                Employee.employee_code.ilike(term),
                Employee.email.ilike(term),
            )
        )
    if status:
        base_stmt = base_stmt.where(Employee.status == status)
    if location_id:
        base_stmt = base_stmt.where(Employee.location_id == location_id)
    if department:
        base_stmt = base_stmt.where(EmployeeEmploymentDetails.department == department)

    total = int((await db.scalar(select(func.count()).select_from(base_stmt.subquery()))) or 0)

    sort_col = {
        "last_name": Employee.last_name,
        "first_name": Employee.first_name,
        "employee_code": Employee.employee_code,
        "status": Employee.status,
        "created_at": Employee.created_at,
    }.get(sort_by, Employee.last_name)
    order_expr = sort_col.desc() if sort_dir.lower() == "desc" else sort_col.asc()

    rows = (
        await db.execute(
            base_stmt.order_by(order_expr, Employee.id.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()

    return PaginatedEmployeesResponse(
        items=[_to_employee_response(emp, details) for emp, details in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


async def update_employee(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    employee_id: UUID,
    payload: EmployeeUpdate,
    ip_hash: str | None = None,
) -> EmployeeResponse:
    emp = await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        details = await db.scalar(
            select(EmployeeEmploymentDetails).where(EmployeeEmploymentDetails.employee_id == emp.id)
        )
        return _to_employee_response(emp, details)

    await _validate_employee_links(
        db,
        business_id=tenant.business.id,
        user_id=updates.get("user_id", emp.user_id),
        location_id=updates.get("location_id", emp.location_id),
        manager_employee_id=updates.get("manager_employee_id", emp.manager_employee_id),
        self_employee_id=emp.id,
    )

    for field, val in updates.items():
        if isinstance(val, str):
            val = val.strip()
            if field in {"email", "emergency_contact_email"}:
                val = val.lower()
            elif field in {"postcode", "country"}:
                val = val.upper()
        setattr(emp, field, val)

    await db.flush()
    await db.refresh(emp)
    await record_audit_event(
        db,
        action="employee.updated",
        entity_type="employee",
        entity_id=emp.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"updated_fields": sorted(updates.keys())},
    )
    details = await db.scalar(
        select(EmployeeEmploymentDetails).where(EmployeeEmploymentDetails.employee_id == emp.id)
    )
    return _to_employee_response(emp, details)


async def change_employee_status(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    employee_id: UUID,
    new_status: str,
    ip_hash: str | None = None,
) -> EmployeeResponse:
    emp = await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)
    if new_status == emp.status:
        return _to_employee_response(emp)

    allowed = _ALLOWED_STATUS_TRANSITIONS.get(emp.status, set())
    if new_status not in allowed:
        raise ValidationError(f"Invalid status transition from '{emp.status}' to '{new_status}'.")

    old_status = emp.status
    emp.status = new_status
    await db.flush()
    await db.refresh(emp)

    await record_audit_event(
        db,
        action="employee.status_changed",
        entity_type="employee",
        entity_id=emp.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"from_status": old_status, "to_status": new_status},
    )
    return _to_employee_response(emp)


def _to_employment_response(
    details: EmployeeEmploymentDetails, *, include_salary: bool
) -> EmploymentDetailsResponse:
    return EmploymentDetailsResponse(
        id=details.id,
        employee_id=details.employee_id,
        employment_type=details.employment_type,
        job_title=details.job_title,
        department=details.department,
        location_id=details.location_id,
        start_date=details.start_date,
        probation_end_date=details.probation_end_date,
        end_date=details.end_date,
        working_hours_per_week=details.working_hours_per_week,
        working_pattern=details.working_pattern,
        pay_amount=details.pay_amount if include_salary else None,
        pay_frequency=details.pay_frequency if include_salary else None,
        salary_restricted=not include_salary,
        manager_employee_id=details.manager_employee_id,
        employment_status=details.employment_status,
        updated_at=details.updated_at,
    )


async def get_employment_details(
    db: AsyncSession,
    *,
    business_id: UUID,
    employee_id: UUID,
    include_salary: bool,
) -> EmploymentDetailsResponse:
    await get_employee_in_tenant(db, business_id=business_id, employee_id=employee_id)
    details = await db.scalar(
        select(EmployeeEmploymentDetails).where(
            EmployeeEmploymentDetails.employee_id == employee_id,
            EmployeeEmploymentDetails.business_id == business_id,
        )
    )
    if details is None:
        raise NotFoundError("Employment details have not been configured for this employee.")
    return _to_employment_response(details, include_salary=include_salary)


async def upsert_employment_details(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    employee_id: UUID,
    payload: EmploymentDetailsUpsert,
    ip_hash: str | None = None,
) -> EmploymentDetailsResponse:
    await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)

    if payload.end_date and payload.end_date < payload.start_date:
        raise ValidationError("Employment end date cannot precede start date.")

    if (
        payload.pay_amount is not None or payload.pay_frequency is not None
    ) and "employee.salary.update" not in tenant.permissions:
        raise PermissionDeniedError("Missing required permission: employee.salary.update.")

    await _validate_employee_links(
        db,
        business_id=tenant.business.id,
        user_id=None,
        location_id=payload.location_id,
        manager_employee_id=payload.manager_employee_id,
        self_employee_id=employee_id,
    )

    details = await db.scalar(
        select(EmployeeEmploymentDetails).where(
            EmployeeEmploymentDetails.employee_id == employee_id,
            EmployeeEmploymentDetails.business_id == tenant.business.id,
        )
    )
    if details is None:
        details = EmployeeEmploymentDetails(
            business_id=tenant.business.id,
            employee_id=employee_id,
            employment_type=payload.employment_type,
            job_title=payload.job_title.strip(),
            department=payload.department.strip() if payload.department else None,
            location_id=payload.location_id,
            start_date=payload.start_date,
            probation_end_date=payload.probation_end_date,
            end_date=payload.end_date,
            working_hours_per_week=payload.working_hours_per_week,
            working_pattern=payload.working_pattern.strip() if payload.working_pattern else None,
            pay_amount=payload.pay_amount,
            pay_frequency=payload.pay_frequency,
            manager_employee_id=payload.manager_employee_id,
            employment_status=payload.employment_status.strip(),
        )
        db.add(details)
    else:
        details.employment_type = payload.employment_type
        details.job_title = payload.job_title.strip()
        details.department = payload.department.strip() if payload.department else None
        details.location_id = payload.location_id
        details.start_date = payload.start_date
        details.probation_end_date = payload.probation_end_date
        details.end_date = payload.end_date
        details.working_hours_per_week = payload.working_hours_per_week
        details.working_pattern = (
            payload.working_pattern.strip() if payload.working_pattern else None
        )
        if "employee.salary.update" in tenant.permissions:
            details.pay_amount = payload.pay_amount
            details.pay_frequency = payload.pay_frequency
        details.manager_employee_id = payload.manager_employee_id
        details.employment_status = payload.employment_status.strip()

    await db.flush()
    await db.refresh(details)

    snapshot = {
        "employment_type": details.employment_type,
        "job_title": details.job_title,
        "department": details.department,
        "start_date": details.start_date.isoformat(),
        "end_date": details.end_date.isoformat() if details.end_date else None,
        "working_hours_per_week": (
            str(details.working_hours_per_week)
            if details.working_hours_per_week is not None
            else None
        ),
        "pay_frequency": details.pay_frequency,
        "employment_status": details.employment_status,
    }
    history = EmployeeEmploymentHistory(
        business_id=tenant.business.id,
        employee_id=employee_id,
        changed_by_user_id=tenant.user.id,
        change_summary=payload.change_summary.strip(),
        snapshot=snapshot,
    )
    db.add(history)
    await db.flush()

    await record_audit_event(
        db,
        action="employment.updated",
        entity_type="employee",
        entity_id=employee_id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"job_title": details.job_title, "employment_type": details.employment_type},
    )
    return _to_employment_response(
        details, include_salary="employee.salary.read" in tenant.permissions
    )


async def list_employment_history(
    db: AsyncSession, *, business_id: UUID, employee_id: UUID
) -> list[EmploymentHistoryResponse]:
    await get_employee_in_tenant(db, business_id=business_id, employee_id=employee_id)
    rows = (
        await db.scalars(
            select(EmployeeEmploymentHistory)
            .where(
                EmployeeEmploymentHistory.business_id == business_id,
                EmployeeEmploymentHistory.employee_id == employee_id,
            )
            .order_by(EmployeeEmploymentHistory.created_at.desc())
        )
    ).all()
    return [
        EmploymentHistoryResponse(
            id=r.id,
            employee_id=r.employee_id,
            changed_by_user_id=r.changed_by_user_id,
            change_summary=r.change_summary,
            snapshot=r.snapshot,
            created_at=r.created_at,
        )
        for r in rows
    ]


async def get_self_employee_profile(db: AsyncSession, *, tenant: TenantContext) -> EmployeeResponse:
    emp = await db.scalar(
        select(Employee).where(
            Employee.business_id == tenant.business.id,
            Employee.user_id == tenant.user.id,
        )
    )
    if emp is None:
        raise NotFoundError("No employee profile is linked to your account in this business.")
    details = await db.scalar(
        select(EmployeeEmploymentDetails).where(EmployeeEmploymentDetails.employee_id == emp.id)
    )
    return _to_employee_response(emp, details)
