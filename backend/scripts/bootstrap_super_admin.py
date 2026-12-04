"""Development-only CLI for bootstrapping an initial Super Admin user.

Requires APP_ENV != 'production' and an explicit BOOTSTRAP_ADMIN_SECRET.
Never hardcodes a password or exposes a public registration endpoint.
"""

import argparse
import asyncio
import getpass
import sys

from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import hash_password, validate_password_strength
from app.database.session import close_db_engine, get_db_session, init_db_engine
from app.modules.auth.models import User
from app.modules.auth.service import normalize_email
from app.modules.rbac.service import ensure_rbac_seeded


async def _bootstrap(email: str, full_name: str, password: str, secret: str) -> None:
    settings = get_settings()
    if settings.app_env == "production":
        raise RuntimeError("Super Admin bootstrap is disabled in production.")
    if not settings.bootstrap_admin_secret or secret != settings.bootstrap_admin_secret:
        raise PermissionError("Invalid or missing BOOTSTRAP_ADMIN_SECRET.")

    validate_password_strength(password)
    init_db_engine(settings)
    try:
        async with get_db_session() as db:
            await ensure_rbac_seeded(db)
            norm_email = normalize_email(email)
            existing = await db.scalar(select(User).where(User.email == norm_email))
            if existing is not None:
                raise RuntimeError(f"User '{norm_email}' already exists.")
            admin = User(
                email=norm_email,
                full_name=full_name.strip(),
                password_hash=hash_password(password),
                is_platform_admin=True,
                is_active=True,
                status="active",
            )
            db.add(admin)
            await db.flush()
            print(f"Bootstrapped development Super Admin: {admin.email} ({admin.id})")
    finally:
        await close_db_engine()


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap dev-only Staffora Super Admin")
    parser.add_argument("--email", required=True)
    parser.add_argument("--full-name", required=True)
    parser.add_argument("--secret", required=True, help="Must match BOOTSTRAP_ADMIN_SECRET")
    args = parser.parse_args()
    password = getpass.getpass("Enter strong Super Admin password: ")
    asyncio.run(_bootstrap(args.email, args.full_name, password, args.secret))
    return 0


if __name__ == "__main__":
    sys.exit(main())
