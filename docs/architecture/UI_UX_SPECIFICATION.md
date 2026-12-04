# Staffora — UI/UX & Design System Specification

**Document Status:** Phase 1.1 Foundation  
**Target Stack:** React, TypeScript, Tailwind CSS, shadcn/ui  
**Modernization baseline:** See [Staffora UI modernization](UI_MODERNIZATION.md) for the current route audit and implemented tokens.  
**Note:** This specification defines the design system and navigation architecture. Actual dashboard views and components will be implemented in later phases.

---

## 1. Design Philosophy

Staffora serves busy UK small business owners, shift managers, and frontline staff (restaurants, takeaways, barbershops, salons). The interface must feel **calm, trustworthy, and effortless**:

- **Minimal & Scannable**: High signal-to-noise ratio; compliance risks and daily shifts are immediately legible without visual clutter.
- **Compliance-First Clarity**: Clear, colour-plus-text status indicators (never colour alone) for Right-to-Work, visa expiries, and shift conflicts.
- **Mobile-Ready Operations**: Business Admins and Managers often use tablets/laptops, while Employees primarily use smartphones on the shop floor.

---

## 2. Visual Identity & Colour Tokens

### 2.1 Brand & Neutral Palette
- **Primary Brand (Deep Navy)**: `#0F2744` (headers, primary sidebar accents, primary CTA hover/active)
- **Secondary Accent (Teal)**: `#0F766E` (primary interactive buttons, active navigation highlights, focus outlines on light surfaces)
- **Canvas Background**: `#F8FAFC` (soft cool neutral page background)
- **Surface / Card Background**: `#FFFFFF` with subtle `#E2E8F0` (`1px`) borders
- **Primary Text**: `#0F172A` (high-contrast slate)
- **Muted / Secondary Text**: `#475569`

### 2.2 Semantic Status Tokens (WCAG AA Compliant)
Every status indicator pairs a semantic tint, border, icon, and explicit label:
- **Compliant / Approved / Active**: Emerald (`#047857` text on `#ECFDF5` surface)
- **Expiring Soon / Pending / Warning**: Amber (`#92400E` text on `#FFFBEB` surface)
- **Expired / Overdue / Rejected / Critical**: Rose (`#BE123C` text on `#FFF1F2` surface)
- **Draft / Neutral / Inactive**: Slate (`#334155` text on `#F1F5F9` surface)

---

## 3. Typography

- **Primary UI Font**: `Inter` (with system fallback `-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`).
- **Monospace Font** (audit IDs, share codes, timestamps): `JetBrains Mono` / system monospace.
- **Type Scale**:
  - Page Title (`h1`): `1.5rem` (`24px`), `font-semibold`, tight tracking
  - Section Heading (`h2`): `1.125rem` (`18px`), `font-semibold`
  - Card Title: `1rem` (`16px`), `font-semibold`
  - Body / Table Cell: `0.875rem` (`14px`), `leading-5`
  - Caption / Helper / Badge: `0.75rem` (`12px`), `font-medium`
- **Tabular Numerals**: Use `tabular-nums` on dates, hours worked, leave balances, and billing amounts.

---

## 4. Layout & Responsive Shell

### 4.1 Desktop & Tablet (`>= 1024px`)
- **Left Sidebar Navigation**: Fixed collapsible sidebar (`240px` expanded, `64px` icon-only collapsed) in Deep Navy (`#0F2744`) or crisp white with navy/teal active pill.
- **Top Utility Bar (`56px`)**: Context indicator (Business Name + Location selector where applicable), Notification bell with unread badge, and User Profile menu.
- **Main Content Area**: Max-width container (`1280px`–`1440px`) on `#F8FAFC` canvas with `24px` padding and consistent `16px`–`24px` grid gaps.

### 4.2 Mobile (`< 768px`)
- Sidebar collapses into a slide-over drawer triggered from the top bar.
- **Employee Portal Mobile Enhancement**: Optional sticky bottom navigation bar for the 4 core daily actions (`Home`, `Rota`, `Clock In`, `Leave`) with `44px x 44px` minimum touch targets.
- Tables gracefully adapt into stacked summary cards on narrow viewports.

---

## 5. Portal-Specific Navigation Architecture

Each portal renders strictly the navigation items permitted for its role:

### 5.1 Super Admin Portal
- `Overview` (Platform health & tenant summary)
- `Businesses` (Tenant directory, provisioning, suspension)
- `Subscriptions` (Plan tiers, billing status)
- `Audit Logs` (Platform-level security & admin events)
- `System Settings` (Feature flags, alert thresholds)
*(No unrestricted navigation to tenant employee HR files or visa documents.)*

### 5.2 Business Admin Portal
- `Dashboard` (Compliance readiness, expiring visas, today's shifts)
- `Employees` (Directory, onboarding, profiles)
- `Compliance` (Right-to-Work checks, Visa expiry tracker, Compliance reports)
- `Documents` (Contracts, policies, acknowledgements)
- `Rota & Attendance` (Weekly rota builder, timesheet approvals)
- `Holiday & Absence` (Leave requests, balances, sickness logs)
- `Locations & Settings` (Branches, roles, business settings)
- `Billing` (Subscription plan & invoices)
- `Audit Logs` (Business-scoped audit trail)

### 5.3 Manager Portal
- `Dashboard` (Location shift overview & pending approvals)
- `My Team` (Assigned location staff directory, non-confidential summary)
- `Rota` (Shift scheduling & publication)
- `Attendance` (Daily clock-ins & timesheet sign-off)
- `Holiday & Absence` (Team leave approvals & rota conflicts)
- `Compliance Alerts` (Actionable expiry warnings for scheduled staff)

### 5.4 Employee Portal
- `Home` (Next shift, pending contract acknowledgements, personal reminders)
- `My Rota` (Weekly/monthly shift schedule)
- `Attendance` (Clock in/out & shift history)
- `Holiday & Leave` (Request time off & view balance)
- `My Documents` (Contracts & policies)
- `My Profile & Status` (Personal details & RTW/visa expiry status)

---

## 6. Reusable UI Component Library (`shadcn/ui` Foundation)

Standardise on a single shared component set under `frontend/src/components/ui/` and domain-shared components under `frontend/src/components/shared/`:

- **Navigation & Layout**: `AppShell`, `PortalSidebar`, `TopBar`, `PageHeader`, `Breadcrumbs`, `EmptyState`, `ErrorState`.
- **Data Display**: `DataTable` (sortable, paginated, responsive), `StatCard`, `StatusBadge` (RTW/Visa/Leave/Rota states), `TimelineList` (audit & check history).
- **Forms & Inputs**: `FormField` (label, input, helper text, inline error), `DatePicker` (UK `DD/MM/YYYY` display, ISO-8601 wire format), `FileDropzone` (type/size validation), `ConfirmDialog` (destructive action safeguard).
- **Feedback**: `Toast` notifications, `AlertBanner` (compliance warnings), `Skeleton` loaders.

---

## 7. Accessibility Standards (WCAG 2.1 AA)

1. **Keyboard Navigation**: Every interactive element (sidebar, dropdowns, modals, date pickers, rota grid cells) must be reachable and operable via keyboard (`Tab`, `Enter`, `Space`, `Escape`, arrow keys).
2. **Focus Visibility**: Clear `2px` keyboard focus outline. Use `#0F766E` on light surfaces and `#5EEAD4` on navy.
3. **Form Accessibility**: Explicit `<label>` associations, `aria-invalid` and `aria-describedby` for validation errors, and clear required-field indicators.
4. **Non-Colour Indicators**: Status badges always include descriptive text and/or an icon alongside colour.
