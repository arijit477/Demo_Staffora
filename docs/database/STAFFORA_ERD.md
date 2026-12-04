# Staffora — Entity Relationship Diagram (ERD)

**Document Status:** Phase 1 Database Design  
**Database Engine:** Neon Serverless PostgreSQL  

```mermaid
erDiagram
    %% Identity & Tenancy
    businesses ||--o{ business_locations : "has locations"
    businesses ||--o{ user_business_memberships : "has members"
    users ||--o{ user_business_memberships : "belongs to"
    roles ||--o{ user_business_memberships : "assigned role"
    roles ||--o{ role_permissions : "grants"
    permissions ||--o{ role_permissions : "mapped to"

    %% Employee Management (Tenant-Owned)
    businesses ||--o{ employees : "owns"
    business_locations ||--o{ employees : "primary location"
    users ||--o| employees : "linked user account"
    employees ||--o| employment_details : "has details"
    employees ||--o{ employment_contracts : "has contracts"
    employees ||--o{ employee_documents : "has documents"

    %% Compliance (Tenant-Owned)
    employees ||--o{ right_to_work_checks : "has RTW checks"
    employees ||--o{ visa_records : "has visa records"
    businesses ||--o{ compliance_reminders : "owns reminders"
    employees ||--o{ compliance_reminders : "subject of"

    %% Workforce Management (Tenant-Owned)
    businesses ||--o{ shifts : "owns shifts"
    business_locations ||--o{ shifts : "scheduled at"
    employees ||--o{ shifts : "assigned to"
    shifts ||--o| attendance_records : "tracked by"
    employees ||--o{ attendance_records : "clocks in"
    attendance_records ||--o{ break_records : "includes breaks"
    employees ||--o{ leave_requests : "submits"
    employees ||--o{ leave_balances : "has balances"

    %% Billing
    subscription_plans ||--o{ subscriptions : "defines plan"
    businesses ||--o{ subscriptions : "subscribes"
    subscriptions ||--o{ payment_records : "generates"

    %% Platform Operations
    businesses ||--o{ notification_logs : "tenant notifications"
    users ||--o{ notification_logs : "recipient"
    businesses ||--o{ audit_logs : "tenant audit events"
    users ||--o{ audit_logs : "actor"

    businesses {
        uuid id PK
        string name
        string slug UK
        string status
        timestamptz created_at
    }
    business_locations {
        uuid id PK
        uuid business_id FK
        string name
        string postcode
        boolean is_active
    }
    users {
        uuid id PK
        string email UK
        string password_hash
        boolean is_platform_admin
        boolean is_active
    }
    user_business_memberships {
        uuid id PK
        uuid user_id FK
        uuid business_id FK
        uuid role_id FK
        string status
    }
    roles {
        uuid id PK
        string code UK
        string name
        string scope
    }
    permissions {
        uuid id PK
        string code UK
        string module
    }
    role_permissions {
        uuid role_id PK,FK
        uuid permission_id PK,FK
    }
    employees {
        uuid id PK
        uuid business_id FK
        uuid primary_location_id FK
        uuid user_id FK
        string employee_code
        string status
    }
    employment_details {
        uuid id PK
        uuid business_id FK
        uuid employee_id FK
        string job_title
        string contract_type
        date start_date
    }
    employment_contracts {
        uuid id PK
        uuid business_id FK
        uuid employee_id FK
        string title
        string storage_key
        string status
    }
    employee_documents {
        uuid id PK
        uuid business_id FK
        uuid employee_id FK
        string category
        string storage_key
        date expires_on
    }
    right_to_work_checks {
        uuid id PK
        uuid business_id FK
        uuid employee_id FK
        string check_method
        string outcome
        date follow_up_due_on
    }
    visa_records {
        uuid id PK
        uuid business_id FK
        uuid employee_id FK
        string visa_type
        date expiry_date
        integer max_weekly_hours
    }
    compliance_reminders {
        uuid id PK
        uuid business_id FK
        uuid employee_id FK
        string reminder_type
        date due_date
        string status
    }
    shifts {
        uuid id PK
        uuid business_id FK
        uuid location_id FK
        uuid employee_id FK
        timestamptz starts_at
        timestamptz ends_at
        string status
    }
    attendance_records {
        uuid id PK
        uuid business_id FK
        uuid employee_id FK
        uuid shift_id FK
        timestamptz clock_in_at
        timestamptz clock_out_at
        string approval_status
    }
    break_records {
        uuid id PK
        uuid business_id FK
        uuid attendance_record_id FK
        timestamptz started_at
        timestamptz ended_at
        boolean is_paid
    }
    leave_requests {
        uuid id PK
        uuid business_id FK
        uuid employee_id FK
        string leave_type
        date start_date
        date end_date
        string status
    }
    leave_balances {
        uuid id PK
        uuid business_id FK
        uuid employee_id FK
        integer leave_year
        numeric entitled_days
        numeric used_days
    }
    subscription_plans {
        uuid id PK
        string code UK
        string name
        integer price_pence_monthly
        integer max_employees
    }
    subscriptions {
        uuid id PK
        uuid business_id FK
        uuid plan_id FK
        string status
        timestamptz current_period_end
    }
    payment_records {
        uuid id PK
        uuid business_id FK
        uuid subscription_id FK
        integer amount_pence
        string status
        timestamptz paid_at
    }
    notification_logs {
        uuid id PK
        uuid business_id FK
        uuid user_id FK
        string channel
        string status
        timestamptz sent_at
    }
    audit_logs {
        uuid id PK
        uuid business_id FK
        uuid actor_user_id FK
        string action
        string entity_type
        uuid entity_id
        timestamptz created_at
    }
```
