# Staffora P6.7 — Performance & Scalability Report

## 1. Observed Build & Database Indexing Status
- **Frontend Production Bundle (`vite build`)**:
  - `dist/assets/index-CF7Hmi-z.css`: `19.11 kB` (`4.29 kB` gzip)
  - `dist/assets/index-B-VoN0Lg.js`: `441.36 kB` (`121.90 kB` gzip)
- **Database Pooling & Indexes**:
  - SQLAlchemy `AsyncEngine` configured with `pool_size=5`, `max_overflow=10`, `pool_pre_ping=True`, `pool_recycle=300`, `statement_cache_size=0` for Neon PgBouncer compatibility.
  - Composite `(business_id, ...)` indexes present on employees, documents, contracts, reminders, shifts, attendance, leave requests, invoices, notifications, and outbox.
- **Load Testing (k6 / Locust)**: **NOT EXECUTED** on this local host (requires dedicated staging API + Redis + Neon staging branch).
