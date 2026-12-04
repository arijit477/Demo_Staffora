# STAFFORA — MASTER UI/UX MODERNIZATION PROMPT

## Premium Enterprise SaaS Product Design & Frontend Engineering

**Project:** Staffora  
**Phase:** Phase 6.UI — Complete UI/UX Modernization  
**Product Category:** HR, Compliance and Workforce Management SaaS  
**Target Market:** United Kingdom  
**Design Standard:** Premium commercial SaaS  
**Execution Agent:** OpenAI Codex  
**Execution Mode:** Sequential implementation with visual and functional verification

---

# 1. YOUR ROLE

Act as an experienced:

- Senior Product Designer
- Senior UI/UX Designer
- Design System Architect
- Senior React Frontend Engineer
- Interaction Designer
- Accessibility Specialist
- Frontend Performance Engineer

You are responsible for transforming Staffora from its existing functional interface into a polished, professional, commercially viable SaaS product.

Do not behave like a developer who simply installs a component library and applies default styling.

Think like a professional product designer who understands:

- Visual hierarchy
- Information architecture
- User psychology
- Cognitive load
- Enterprise usability
- Interaction design
- Design consistency
- Accessibility
- Responsive design
- Data visualization
- Business workflows

Every design decision must serve a functional purpose.

The final product must not look like a generic admin template, an unfinished proof of concept or a stereotypical AI-generated website.

---

# 2. PROJECT CONTEXT

Staffora is a multi-tenant HR, employee compliance and workforce management SaaS platform for UK small businesses.

Target businesses include:

- Restaurants
- Takeaways
- Cafés
- Salons
- Barbershops
- Retail businesses
- Small hospitality businesses
- Other small and medium-sized organizations

Existing functionality includes:

- Authentication
- Business onboarding
- Multi-business management
- Role-based access control
- Employee management
- Employment history
- Contracts
- Private document management
- Right-to-work tracking
- Visa tracking
- Compliance reminders
- Shift scheduling
- Attendance management
- Leave management
- Subscription billing
- Notification centre
- Notification preferences
- Business settings
- Audit logging

The backend and database architecture already exist.

This assignment is primarily a frontend and product design modernization exercise.

Do not rebuild the backend or replace existing business logic.

---

# 3. MANDATORY INITIAL REPOSITORY AUDIT

Before making any changes, inspect the existing project.

Read all relevant documentation, including:

- AGENTS.md
- README.md
- PRD.md
- SYSTEM_ARCHITECTURE.md
- UI_UX_SPECIFICATION.md
- Previous phase implementation reports
- Existing frontend documentation
- Existing API documentation

Inspect:

- Frontend directory structure
- package.json
- Dependency lockfiles
- Existing Tailwind configuration
- Existing CSS files
- Existing shadcn/ui components
- Existing layout components
- Routing configuration
- Authentication state
- Business context
- API integration layer
- TanStack Query configuration
- Zustand stores
- Forms and validation
- Existing charts
- Existing tables
- Existing responsive behavior
- Existing frontend tests
- Current Git status

Identify all existing application routes and screens.

Do not assume that suggested file paths match the actual repository.

Do not overwrite unrelated changes or interfere with ongoing Phase 6 backend work.

## 3.1 Visual audit

Start the application using its documented development workflow.

Use available browser automation tools or Playwright to inspect the actual rendered interface.

Capture baseline screenshots of:

- Login
- Registration
- Business onboarding
- Dashboard
- Employee directory
- Employee profile
- Compliance dashboard
- Document management
- Shift scheduling
- Attendance
- Leave management
- Billing
- Notifications
- Settings
- Mobile navigation

Inspect the application at desktop, tablet and mobile viewport sizes.

Use fictional demo data only.

Do not capture real employee personal information or sensitive documents.

## 3.2 Evaluate existing design problems

Identify:

- Weak visual hierarchy
- Inconsistent spacing
- Inconsistent typography
- Excessive card usage
- Poor information density
- Unnecessary whitespace
- Inconsistent button styles
- Poorly designed tables
- Weak navigation
- Unclear status indicators
- Inconsistent form layouts
- Missing loading states
- Missing empty states
- Poor responsive behavior
- Accessibility problems
- Generic AI-generated design patterns

Create:

`docs/ui-ux/UI_AUDIT_REPORT.md`

For each issue, include:

- Affected screen
- Existing problem
- User impact
- Recommended improvement
- Priority
- Implementation approach

Do not claim visual inspection was performed if browser execution is unavailable.

---

# 4. DESIGN VISION

## Design direction: Modern Workforce Intelligence

Create a calm, confident, premium enterprise SaaS experience.

The product should communicate:

- Trust
- Professionalism
- Clarity
- Security
- Efficiency
- Reliability
- Ease of use

## Design inspiration

Use the following products as design references:

### Linear

Reference for:

- Navigation architecture
- Typography
- Information hierarchy
- Keyboard interactions
- Minimalism
- Consistent spacing
- Functional micro-interactions

### Deel

Reference for:

- Employee management
- HR workflows
- Employee profiles
- Onboarding experiences
- Administrative interfaces

### Rippling

Reference for:

- Workforce management
- Enterprise information architecture
- Data-heavy interfaces
- Employee directories
- Modular navigation

### Stripe

Reference for:

- Billing interfaces
- Analytics
- Data visualization
- Status presentation
- Financial information hierarchy

Do not directly clone these products.

Create an original Staffora visual identity using their design principles.

---

# 5. STRICT ANTI-AI-GENERATED DESIGN RULES

Avoid:

- Excessive gradients
- Unnecessary glassmorphism
- Neon effects
- Glowing buttons
- Decorative background blobs
- Excessive shadows
- Oversized rounded corners
- Oversized dashboard headings
- Random icon colors
- Unnecessary illustrations
- Excessive animations
- Generic hero sections inside dashboards
- Every section being wrapped inside a card
- Unnecessary nested cards
- Decorative charts without business value
- Large empty dashboard areas
- Inconsistent spacing
- Excessive badges
- Random font families
- Unnecessary emojis
- Excessive marketing language inside application pages
- Fake metrics
- Non-functional buttons
- Placeholder functionality presented as complete

Use:

- Restrained color
- Clear hierarchy
- Purposeful whitespace
- Subtle borders
- Compact information layouts
- Consistent components
- Meaningful status indicators
- Real application data
- Functional interactions
- Professional microcopy
- Accessible controls

The interface should feel intentionally designed by a professional product design team.

---

# 6. APPROVED FRONTEND TECHNOLOGY STACK

Preserve the existing:

- React
- TypeScript
- Vite
- Tailwind CSS
- React Router
- TanStack Query
- Zustand
- React Hook Form
- Zod
- Lucide React
- Vitest

## 6.1 Primary UI libraries

Use shadcn/ui as the primary component system.

Use compatible Radix UI primitives for accessible interactions where required.

Recommended components:

- Button
- Input
- Textarea
- Select
- Checkbox
- Radio Group
- Switch
- Dialog
- Alert Dialog
- Sheet
- Drawer
- Dropdown Menu
- Context Menu
- Popover
- Tooltip
- Tabs
- Accordion
- Avatar
- Badge
- Skeleton
- Separator
- Breadcrumb
- Command
- Calendar
- Date Picker
- Table
- Pagination
- Sidebar
- Scroll Area
- Progress
- Alert

Do not install every component unnecessarily.

## 6.2 Supporting libraries

Use the following libraries where appropriate:

| Library | Responsibility |
|---|---|
| shadcn/ui | Primary component system |
| Radix UI | Accessible primitives |
| Tailwind CSS | Styling and design tokens |
| Origin UI | Reference patterns and selected reusable components |
| TanStack Table | Advanced data tables |
| Recharts | Data visualization |
| Motion | Functional micro-interactions |
| Sonner | Toast notifications |
| cmdk | Command palette |
| React DayPicker | Date selection |
| FullCalendar | Scheduling, if appropriate |
| Lucide React | Icon system |
| TanStack Virtual | Large dataset virtualization, if needed |

Inspect existing dependencies before installing anything.

Verify package compatibility with the existing React, TypeScript and Tailwind versions.

Review licensing before importing third-party components.

Use free and appropriately licensed components only unless explicit approval is provided.

Do not introduce paid UI kits or premium calendar features without approval.

Do not install Material UI, Ant Design, Chakra UI or another competing full UI framework alongside shadcn/ui.

Avoid unnecessary dependencies.

---

# 7. DESIGN SYSTEM FOUNDATION

Create a centralized Staffora design system.

## 7.1 Color system

Use a light-first enterprise color palette.

### Brand colors

- Primary: #4338CA
- Primary hover: #3730A3
- Primary subtle: #EEF2FF
- Primary foreground: #FFFFFF

### Neutral colors

- Application background: #F8FAFC
- Surface: #FFFFFF
- Primary text: #0F172A
- Secondary text: #475569
- Muted text: #64748B
- Border: #E2E8F0
- Subtle background: #F1F5F9

### Semantic colors

Success:

- Foreground: #166534
- Background: #DCFCE7

Warning:

- Foreground: #92400E
- Background: #FEF3C7

Danger:

- Foreground: #991B1B
- Background: #FEE2E2

Information:

- Foreground: #1E40AF
- Background: #DBEAFE

Use semantic design tokens instead of hardcoding colors throughout components.

Adapt these values where necessary to meet accessibility contrast requirements.

Do not use status colors as decorative colors.

## 7.2 Typography

Use Inter as the primary application font.

Use Geist Sans only if the existing project has a compelling reason to retain it.

Prefer self-hosted or locally bundled font assets with appropriate licensing.

Avoid unnecessary third-party font requests.

Typography scale:

| Element | Size | Weight |
|---|---:|---:|
| Page title | 28–32px | 600 |
| Section heading | 18–20px | 600 |
| Subsection heading | 16px | 600 |
| Card heading | 14–16px | 500–600 |
| Body | 14px | 400 |
| Table content | 13–14px | 400 |
| Secondary text | 12–13px | 400 |
| Form labels | 13–14px | 500 |
| KPI value | 28–36px | 600 |

Use tabular numerals for metrics, dates, times and financial amounts where appropriate.

Maintain readable line heights.

Avoid excessively small text.

## 7.3 Spacing system

Use a consistent spacing scale:

- 4px
- 8px
- 12px
- 16px
- 20px
- 24px
- 32px
- 40px
- 48px
- 64px

Use an 8px-based layout rhythm with 4px subdivisions.

Do not introduce arbitrary spacing values without a clear reason.

## 7.4 Layout dimensions

- Expanded sidebar: approximately 248px
- Collapsed sidebar: approximately 64px
- Top navigation: approximately 64px
- Desktop content padding: 24–32px
- Tablet content padding: 20–24px
- Mobile content padding: 16px
- Standard card radius: 10–12px
- Input radius: 6–8px
- Button radius: 6–8px
- Standard input height: 40px
- Standard table row height: 48–56px
- Standard border: 1px

Use responsive dimensions rather than fixed widths that cause overflow.

## 7.5 Shadows and elevation

Use:

- Minimal shadows for cards
- Moderate elevation for dropdowns
- Appropriate elevation for dialogs
- Clear focus indicators
- Subtle separation between surfaces

Prefer borders and background contrast over heavy shadows.

## 7.6 Iconography

Use Lucide React consistently.

Recommended icon sizes:

- Inline icons: 14–16px
- Standard controls: 16–18px
- Navigation icons: 18–20px
- Empty state icons: 32–40px

Use consistent stroke widths.

Do not mix multiple icon libraries.

## 7.7 Design tokens

Create or update the existing centralized styling system.

Suggested logical structure:

```text
src/styles/
├── globals.css
├── tokens.css
└── themes.css
```

Define semantic tokens for:

- Background
- Foreground
- Card
- Popover
- Primary
- Secondary
- Muted
- Accent
- Border
- Input
- Ring
- Success
- Warning
- Destructive
- Information
- Sidebar
- Chart colors
- Typography
- Spacing
- Radius
- Elevation
- Animation duration

Follow the installed Tailwind version's recommended configuration approach.

Do not create duplicate Tailwind configurations.

Light mode is the primary design requirement.

Only implement dark mode if it can be completed consistently without compromising the primary redesign.

---

# 8. PROFESSIONAL FRONTEND ARCHITECTURE

Preserve the existing feature-based architecture.

Create shared components where reuse is justified.

Suggested logical organization:

```text
frontend/
├── src/
│   ├── app/
│   ├── assets/
│   ├── components/
│   │   ├── ui/
│   │   ├── layout/
│   │   ├── data-table/
│   │   ├── charts/
│   │   ├── forms/
│   │   ├── feedback/
│   │   └── shared/
│   ├── features/
│   │   ├── auth/
│   │   ├── onboarding/
│   │   ├── dashboard/
│   │   ├── employees/
│   │   ├── compliance/
│   │   ├── documents/
│   │   ├── scheduling/
│   │   ├── attendance/
│   │   ├── leave/
│   │   ├── billing/
│   │   ├── notifications/
│   │   └── settings/
│   ├── hooks/
│   ├── lib/
│   ├── services/
│   ├── stores/
│   ├── styles/
│   └── types/
```

This is a logical reference, not a mandatory restructuring instruction.

Do not move working files merely to match this directory tree.

## Reusable component requirements

Create or improve components such as:

- AppShell
- AppSidebar
- AppHeader
- MobileNavigation
- BusinessSwitcher
- UserMenu
- PageHeader
- PageContainer
- BreadcrumbNavigation
- CommandPalette
- MetricCard
- StatusBadge
- DataTable
- DataTableToolbar
- DataTablePagination
- FilterPopover
- SearchInput
- DateRangePicker
- EmptyState
- ErrorState
- LoadingSkeleton
- ConfirmationDialog
- DetailSheet
- FormSection
- NotificationItem
- ChartContainer

Avoid oversized components containing unrelated responsibilities.

Use strongly typed props.

Do not create unnecessary wrapper components around every HTML element.

---

# 9. STAGE UI.1 — DESIGN AUDIT AND VISUAL FOUNDATION

Complete the repository and visual audit.

Implement:

- Design tokens
- Typography
- Semantic colors
- Spacing
- Borders
- Elevation
- Focus states
- Global styles
- Icon conventions

Establish reusable design patterns for:

- Page headers
- Section headers
- Forms
- Tables
- Cards
- Dialogs
- Drawers
- Status indicators
- Empty states
- Loading states
- Error states

Create a design system specification.

Where useful, create a development-only component showcase.

Do not expose internal design playgrounds in production.

## Deliverables

- `docs/ui-ux/UI_AUDIT_REPORT.md`
- `docs/ui-ux/DESIGN_SYSTEM.md`
- `docs/ui-ux/UI_IMPLEMENTATION_PLAN.md`

Run baseline regression tests before proceeding.

---

# 10. STAGE UI.2 — COMPONENT LIBRARY MODERNIZATION

Modernize existing shared UI components using shadcn/ui and compatible primitives.

## 10.1 Buttons

Define consistent variants:

- Primary
- Secondary
- Outline
- Ghost
- Destructive
- Link

Support:

- Loading state
- Disabled state
- Icon placement
- Accessible focus
- Appropriate sizes

Use one primary action per major interface region.

## 10.2 Forms

Implement:

- Consistent labels
- Required indicators
- Helper text
- Inline validation
- Error summaries where useful
- Proper input spacing
- Grouped form sections
- Accessible field associations
- Unsaved change protection
- Loading and submission states

Preserve React Hook Form and Zod integration.

Do not replace existing validation rules.

## 10.3 Data tables

Use TanStack Table for advanced data-heavy screens.

Support where applicable:

- Search
- Sorting
- Pagination
- Column visibility
- Advanced filters
- Row selection
- Row actions
- Sticky headers
- Responsive behavior
- Loading skeletons
- Empty states
- Error states

Use server-side pagination, filtering and sorting where supported by existing APIs.

Do not fetch every employee record into the browser solely to implement filtering.

Only implement bulk actions and exports where the existing backend supports them.

## 10.4 Dialogs and side sheets

Use dialogs for:

- Confirmations
- Short focused tasks
- Destructive action warnings

Use side sheets for:

- Record previews
- Employee quick details
- Shift editing
- Leave request reviews
- Document details

Use dedicated pages for complex workflows.

Avoid placing long multi-step forms inside small modals.

## 10.5 Feedback states

Implement consistent:

- Skeleton loading
- Toast notifications using Sonner
- Inline errors
- Retry actions
- Empty states
- Permission denied states
- Network failure states

Do not display success messages before the backend confirms success.

## Deliverable

`docs/ui-ux/COMPONENT_LIBRARY.md`

---

# 11. STAGE UI.3 — APPLICATION SHELL AND NAVIGATION

Redesign the entire authenticated application shell.

## 11.1 Sidebar

Create a professional, collapsible sidebar.

Use:

- Staffora wordmark
- Business switcher
- Grouped navigation
- Lucide icons
- Clear active route indication
- Subtle hover states
- Collapsed icon-only mode
- Tooltips when collapsed
- Responsive mobile navigation

Suggested navigation hierarchy:

### Workspace

- Overview
- People

### HR & Compliance

- Employees
- Contracts
- Documents
- Compliance

### Workforce

- Scheduling
- Attendance
- Leave Management

### Administration

- Billing
- Notifications
- Settings

Avoid duplicate routes and navigation entries.

Adapt the hierarchy to the existing application.

Use nested navigation only where it improves usability.

Do not introduce unnecessary navigation depth.

## 11.2 Business switcher

Display:

- Current business
- Business initials or existing logo
- Available businesses
- Current selection
- Existing business-switching actions

Preserve server-verified tenant switching.

Clear or appropriately invalidate tenant-specific query caches when switching businesses.

Never expose data from the previously active business.

## 11.3 Top navigation

Include:

- Breadcrumbs
- Global search or command palette trigger
- Notification indicator
- User avatar
- Account menu

Keep the header compact.

Avoid duplicating sidebar navigation.

## 11.4 Command palette

Use cmdk or the existing shadcn Command component.

Support:

- Ctrl + K on Windows
- Cmd + K on macOS
- Keyboard navigation
- Escape to close
- Page navigation
- Authorized quick actions

Suggested actions:

- Add employee
- Create shift
- Upload document
- Open compliance dashboard
- Review leave requests
- Open business settings

Only expose actions permitted for the current user.

If a global record-search API does not exist, implement navigation and supported quick actions rather than fake global search.

## 11.5 Role-aware navigation

Preserve role-specific navigation for:

- Super Admin
- Business Admin
- Manager
- Employee

Frontend visibility is not authorization.

Do not weaken existing backend permission checks.

## Deliverable

`docs/ui-ux/APPLICATION_SHELL.md`

---

# 12. STAGE UI.4 — DASHBOARD AND ANALYTICS REDESIGN

The dashboard must become an actionable business overview rather than a collection of generic cards.

## 12.1 Page structure

Use a responsive 12-column desktop layout.

Suggested hierarchy:

1. Compact page header
2. Primary business action
3. Key performance indicators
4. Items requiring attention
5. Workforce analytics
6. Compliance overview
7. Upcoming shifts
8. Recent activity

Prioritize important information above decorative analytics.

## 12.2 KPI cards

Display supported metrics such as:

- Total employees
- Compliance status
- Employees on shift
- Pending leave requests
- Upcoming compliance expirations
- Attendance exceptions

Each KPI card should include:

- Clear metric label
- Prominent numeric value
- Relevant context
- Meaningful status or trend when actual data exists
- Navigation to relevant records where appropriate

Do not invent growth percentages.

Do not display fake analytics.

If a metric cannot be derived from existing APIs, omit it or clearly represent its unavailable state.

## 12.3 Workforce activity

Use Recharts where appropriate.

Display supported data such as:

- Scheduled versus actual working hours
- Attendance trends
- Workforce distribution
- Leave activity

Chart requirements:

- Clear axes
- Accessible labels
- Consistent chart colors
- Meaningful tooltips
- Responsive sizing
- Appropriate legends
- Empty states
- Loading states

Avoid unnecessary pie charts, 3D charts and decorative animations.

## 12.4 Compliance overview

Display:

- Compliant records
- Expiring records
- Expired records
- Missing records

Use a compact status distribution or donut chart only when useful.

Include clear actions to review affected records.

Do not describe stored records as official legal right-to-work verification.

## 12.5 Requires attention

Create an actionable list for:

- Expiring right-to-work records
- Expiring visa records
- Missing documents
- Pending leave approvals
- Scheduling conflicts
- Attendance exceptions

Only show supported and authorized information.

Each item should communicate:

- Issue
- Relevant record
- Priority
- Due date or relevant time
- Available action

## 12.6 Role-specific dashboard

Adapt dashboard content to the user's existing permissions.

Business administrators should see organization-wide information.

Managers should see their authorized operational information.

Employees should see their own shifts, attendance, leave and notifications.

Do not expose organization-wide HR data to unauthorized employees.

## Deliverable

`docs/ui-ux/DASHBOARD_DESIGN.md`

---

# 13. STAGE UI.5 — HR AND COMPLIANCE INTERFACES

## 13.1 Employee directory

Create a professional employee management interface.

Page header:

- Employees
- Total employee count
- Add employee action

Toolbar:

- Search
- Location filter
- Employment status filter
- Compliance status filter
- Additional supported filters
- Column visibility

Table columns should use existing supported fields:

- Employee name
- Avatar or initials
- Job title
- Location
- Employment type
- Employment status
- Compliance status
- Relevant dates
- Row actions

Do not introduce unsupported employee attributes.

Use subtle row hover states.

Use a row action menu rather than multiple visible buttons in every row.

Support employee detail navigation and quick preview where appropriate.

## 13.2 Employee profile

Create a dedicated employee profile experience.

Profile header:

- Avatar or initials
- Full name
- Job title
- Employment status
- Location
- Authorized actions

Suggested tabs:

- Overview
- Employment
- Contracts
- Documents
- Compliance
- Attendance
- Leave

Only display tabs supported by the current application and user permissions.

Organize information into readable sections.

Use definition-list layouts for read-only information.

Use consistent edit actions.

Avoid presenting every field inside a separate card.

## 13.3 Employee creation and editing

Use a structured form with logical sections:

- Personal information
- Contact information
- Employment information
- Business location
- Relevant compliance information

Preserve existing required fields and validation.

Do not introduce unnecessary personal data collection.

Provide:

- Clear labels
- Inline errors
- Save and cancel actions
- Unsaved changes warning
- Submission progress

## 13.4 Compliance centre

Design a risk-focused interface.

Use:

- Compliance summary
- Expiry timeline
- Status filters
- Search
- Relevant record categories
- Prioritized records requiring action

Present statuses consistently:

- Compliant
- Expiring soon
- Expired
- Missing
- Pending review, where supported

Never rely on color alone to communicate status.

Use text labels and meaningful icons.

Include actual expiry dates.

Use UK date formatting.

## 13.5 Contracts

Create a professional contract management interface.

Display supported information such as:

- Employee
- Contract type
- Start date
- End date
- Status
- Version
- Last updated

Provide:

- Contract detail view
- Version history
- Authorized editing
- Authorized document access

Do not modify contract versioning behavior.

## 13.6 Document management

Create a searchable document library.

Display:

- File type
- Document name
- Employee
- Category
- Upload date
- Expiry date
- Version
- Status

Use file-type icons.

Provide upload progress and validation feedback.

Use a detail sheet for document metadata and version history.

Only provide document previews where the existing private storage architecture supports secure access.

Never expose permanent public document URLs.

Never store sensitive document URLs in persistent browser storage.

Do not weaken document authorization.

## Deliverable

`docs/ui-ux/HR_COMPLIANCE_DESIGN.md`

---

# 14. STAGE UI.6 — WORKFORCE MANAGEMENT INTERFACES

## 14.1 Shift scheduling

Create a professional weekly workforce rota.

Reference modern scheduling interfaces used by commercial workforce management platforms.

Desktop layout:

- Employee rows
- Day columns
- Shift blocks
- Current day indicator
- Location filters
- Date navigation
- Week selector
- Scheduling conflict indicators

Shift blocks should communicate:

- Start time
- End time
- Relevant role or location
- Shift status
- Conflict information where applicable

Use restrained color coding.

Do not assign random colors to every employee.

Support existing:

- Shift creation
- Shift editing
- Shift deletion
- Schedule publication
- Availability
- Conflict detection

Use side sheets for shift editing.

Evaluate FullCalendar against the existing scheduling architecture.

A custom CSS grid-based weekly rota may be more appropriate than a generic calendar for employee-row scheduling.

Do not use premium FullCalendar resource views without licensing approval.

Implement drag-and-drop only if the existing API supports safe updates and the interaction can preserve validation and conflict handling.

Provide an accessible alternative to drag-and-drop.

Do not introduce optimistic changes that incorrectly represent a failed scheduling update.

Mobile layout:

- Daily agenda
- Employee shift list
- Date navigation
- Compact shift cards

Do not force the full desktop scheduling grid onto narrow mobile screens.

## 14.2 Attendance

Create an operational attendance dashboard.

Display supported metrics:

- Currently clocked in
- On break
- Clocked out
- Attendance exceptions

Attendance table:

- Employee
- Date
- Clock-in time
- Clock-out time
- Break duration
- Working duration
- Attendance status

Use tabular numerals for time values.

Preserve existing clock-in, clock-out and break workflows.

Use a focused review sheet for attendance corrections.

Display audit history where supported.

Never introduce biometric or GPS tracking.

## 14.3 Leave management

Create a clear leave management experience.

Suggested layout:

- Leave balance summary
- Pending requests
- Approved requests
- Team absence calendar

Leave request rows should communicate:

- Employee
- Leave type
- Start date
- End date
- Duration
- Status

Use clear approve and reject actions for authorized users.

Show confirmation and submission states.

Display the impact on leave balance when supported by existing data.

Preserve atomic approval behavior and scheduling integration.

## 14.4 Timezone and date handling

Preserve existing Europe/London timezone handling.

Do not introduce regressions involving:

- British Summer Time
- Overnight shifts
- Ambiguous local times
- Date boundaries
- Leave calculations

Use consistent UK formatting:

- Dates: DD/MM/YYYY or clear written dates
- Time: 24-hour format
- Currency: GBP

## Deliverable

`docs/ui-ux/WORKFORCE_DESIGN.md`

---

# 15. STAGE UI.7 — BILLING, NOTIFICATIONS, SETTINGS AND AUTHENTICATION

## 15.1 Billing and subscriptions

Design a Stripe-inspired billing interface.

Suggested sections:

- Current subscription
- Subscription status
- Current plan
- Employee usage
- Location usage
- Renewal information
- Manage subscription
- Invoice history

Use clear usage indicators.

Use appropriate warning states when limits are approached.

Preserve existing Stripe Checkout and Customer Portal integration.

Do not create custom payment card forms.

Do not invent commercial subscription prices.

Clearly label development and test subscription plans.

Do not display mock payment success as an actual completed payment.

## 15.2 Notification centre

Create a polished notification experience.

Support existing functionality:

- Unread count
- Notification list
- Mark as read
- Mark all as read
- Notification categories
- Notification preferences

Provide a compact header notification panel.

Retain a dedicated notification page for full history.

Group notifications by date where useful.

Use relevant icons and concise text.

Link to related records only when authorized and supported.

Preserve recipient and tenant isolation.

## 15.3 Notification preferences

Use clear preference sections:

- In-app notifications
- Email notifications
- SMS notifications
- Supported notification categories

Use accessible switches and explanatory text.

Preserve SMS opt-out rules.

Do not allow visual controls to bypass backend consent restrictions.

## 15.4 Business settings

Organize settings into logical sections:

- Business profile
- Locations
- Team and permissions
- Workforce settings
- Notification preferences
- Account settings
- Billing

Adapt to existing routes and functionality.

Avoid a single oversized settings form.

Use contextual save actions.

Place destructive actions in a clearly separated section.

## 15.5 Login

Create a premium authentication screen.

Desktop:

- Restrained branded visual panel
- Focused login form
- Strong typography
- Clear form hierarchy
- Minimal distractions

Mobile:

- Single-column layout
- Compact Staffora branding
- Accessible form controls
- Clear primary action

Do not add non-functional social login buttons.

Do not add password reset links unless the corresponding workflow exists.

Preserve existing authentication and CSRF behavior.

## 15.6 Registration

Create a consistent registration experience.

Use:

- Clear form labels
- Password requirements
- Inline validation
- Submission states
- Existing terms and privacy links where available

Do not invent legal documents or policies.

## 15.7 Business onboarding

Create a guided onboarding experience.

Use a clear progress indicator if the existing workflow contains multiple logical steps.

Possible sections:

- Business details
- Business location
- Initial workspace configuration
- Completion

Only request information supported by the existing onboarding API.

Avoid unnecessary steps.

Preserve atomic business and owner membership creation.

## Deliverable

`docs/ui-ux/ACCOUNT_BILLING_AUTH_DESIGN.md`

---

# 16. STAGE UI.8 — RESPONSIVE DESIGN, ACCESSIBILITY AND VISUAL QA

## 16.1 Responsive breakpoints

Verify the interface at:

- 360px
- 390px
- 768px
- 1024px
- 1280px
- 1440px
- 1920px

These are testing viewport targets, not mandatory CSS breakpoints.

Ensure:

- No unintended horizontal overflow
- No overlapping components
- No clipped form controls
- No inaccessible actions
- No unreadable tables
- No broken navigation
- No overflowing dialogs
- No excessive whitespace

Use appropriate mobile alternatives for complex data tables and calendars.

## 16.2 Accessibility

Target WCAG 2.2 AA.

Verify:

- Text contrast
- Keyboard navigation
- Visible focus states
- Form labels
- Semantic headings
- Accessible dialogs
- Focus trapping
- Focus restoration
- Screen reader announcements
- Error messages
- Accessible tooltips
- Meaningful button labels
- Touch target sizes
- Reduced motion support

Use automated accessibility testing where available.

Consider axe-core integration with Playwright.

Do not claim accessibility certification based solely on automated tests.

## 16.3 Motion and interactions

Use Motion selectively.

Recommended durations:

- Button interaction: 100–150ms
- Dropdown: 120–180ms
- Dialog: 150–200ms
- Sidebar transition: 180–250ms
- Side sheet: 200–250ms

Use subtle opacity and transform transitions.

Respect prefers-reduced-motion.

Do not animate every card or table row.

Avoid:

- Continuous animations
- Excessive entrance effects
- Parallax
- Bouncing icons
- Decorative loading animations

Interactions must feel fast and predictable.

## 16.4 Microcopy

Use professional British English.

Examples:

Instead of:

"Oops! Something went wrong!"

Use:

"Unable to load employees. Please try again."

Instead of:

"No data found"

Use:

"No employees match your current filters."

Instead of:

"Success!"

Use:

"Employee details updated."

Use concise, actionable messages.

Avoid unnecessary exclamation marks and marketing language.

## 16.5 Empty states

Every major data-driven screen must have an appropriate empty state.

Examples:

Employees:

"No employees yet. Add your first employee to start managing your workforce."

Compliance:

"No compliance records match your filters."

Scheduling:

"No shifts scheduled for this week."

Notifications:

"You're all caught up."

Only include actions the user is authorized to perform.

## 16.6 Loading states

Use layout-matched skeletons.

Preserve the dimensions of expected content where practical.

Avoid layout shifts.

Do not show a full-page spinner for small background updates.

## 16.7 Error states

Handle:

- API errors
- Network errors
- Unauthorized access
- Permission denied
- Validation failures
- Missing records
- Session expiration

Provide appropriate recovery actions.

Never expose raw backend stack traces.

## Deliverable

`docs/ui-ux/RESPONSIVE_ACCESSIBILITY_REPORT.md`

---

# 17. PERFORMANCE REQUIREMENTS

The redesign must not significantly degrade frontend performance.

Review:

- JavaScript bundle size
- Route-level code splitting
- Chart library imports
- Icon imports
- Component re-rendering
- Large table rendering
- Calendar rendering
- Duplicate API requests
- Query cache behavior
- Font loading
- Image loading
- Layout shifts

Use lazy loading for large feature modules where appropriate.

Use virtualization only when actual dataset size justifies it.

Avoid unnecessary animation libraries and duplicate dependencies.

Measure the production build before and after modernization.

Record:

- Bundle size
- Build duration
- Representative page loading behavior
- Relevant Lighthouse metrics where available
- Performance regressions

Do not fabricate performance measurements.

---

# 18. SECURITY AND FUNCTIONAL PRESERVATION

The UI redesign must preserve:

- Authentication
- Refresh token handling
- HttpOnly cookies
- CSRF protection
- Session revocation
- Business switching
- Tenant isolation
- RBAC
- Subscription entitlements
- Document authorization
- Employee permissions
- Notification recipient isolation
- Existing API contracts
- Existing validation
- Existing audit logging

Do not:

- Store access tokens in localStorage
- Store sensitive employee information unnecessarily
- Bypass authorization checks
- Introduce hardcoded production data
- Replace actual API calls with mock data
- Disable backend validation
- Change database schemas for visual purposes
- Expose sensitive document URLs
- Introduce fake business metrics
- Hide existing functionality without documenting the reason

When an existing API does not support a proposed UI feature:

1. Identify the limitation.
2. Adapt the design to supported functionality.
3. Document the missing capability.
4. Request approval before introducing a new backend requirement.

Do not expand backend scope independently.

---

# 19. VISUAL QUALITY ASSURANCE

Visual verification is mandatory.

Do not consider a page complete merely because its code compiles.

After redesigning each major screen:

1. Start the application.
2. Open the actual route.
3. Inspect the rendered page.
4. Capture a screenshot.
5. Review typography.
6. Review alignment.
7. Review spacing.
8. Review color consistency.
9. Review information hierarchy.
10. Review responsive behavior.
11. Review loading and empty states.
12. Review functional interactions.
13. Correct visible design defects.

Use Playwright or available browser tools.

Use screenshot comparison where practical.

Capture before-and-after screenshots using the same viewport and representative fictional data.

Suggested screenshot structure:

```text
docs/ui-ux/screenshots/
├── before/
│   ├── desktop/
│   └── mobile/
└── after/
    ├── desktop/
    └── mobile/
```

Avoid committing unnecessarily large screenshot collections.

Store only useful visual verification artifacts.

If browser automation is unavailable, report visual verification as blocked.

Do not fabricate screenshots.

---

# 20. DESIGN QUALITY SCORECARD

Evaluate each major screen against the following criteria.

| Criterion | Weight |
|---|---:|
| Visual hierarchy | 15 |
| Design consistency | 15 |
| Information architecture | 10 |
| Functional usability | 15 |
| Typography and spacing | 10 |
| Responsive behavior | 10 |
| Accessibility | 10 |
| Interaction quality | 5 |
| Performance | 5 |
| Professional product appearance | 5 |
| Total | 100 |

Use this as an internal design review rubric.

Target at least 90/100 as a subjective design quality goal.

Do not treat a self-assigned score as independent verification.

Explain deductions and remaining issues.

No page may be approved solely because of a high subjective score if critical functionality or accessibility is broken.

---

# 21. TESTING REQUIREMENTS

Preserve and update existing frontend tests.

Do not delete tests merely because the redesigned interface changes selectors.

Prefer semantic selectors and accessible roles.

Run:

```powershell
npm run typecheck
npm run lint
npm run test
npm run build
```

Use the actual scripts defined in package.json.

Execute relevant Playwright tests.

Verify:

- Authentication
- Business switching
- Employee creation
- Employee editing
- Employee filtering
- Compliance navigation
- Document management
- Shift creation
- Shift editing
- Attendance workflows
- Leave requests
- Leave approvals
- Billing navigation
- Notification actions
- Settings
- Mobile navigation
- Keyboard interactions

Test authorized and unauthorized roles.

Run relevant backend regression tests if shared API integration behavior changes.

Record:

- Exact commands
- Passing tests
- Failed tests
- Skipped tests
- Build results
- Remaining blockers

Do not mark skipped tests as passed.

---

# 22. REQUIRED DOCUMENTATION

Maintain UI modernization documentation within:

```text
docs/ui-ux/
├── UI_AUDIT_REPORT.md
├── UI_IMPLEMENTATION_PLAN.md
├── DESIGN_SYSTEM.md
├── COMPONENT_LIBRARY.md
├── APPLICATION_SHELL.md
├── DASHBOARD_DESIGN.md
├── HR_COMPLIANCE_DESIGN.md
├── WORKFORCE_DESIGN.md
├── ACCOUNT_BILLING_AUTH_DESIGN.md
├── RESPONSIVE_ACCESSIBILITY_REPORT.md
├── VISUAL_QA_REPORT.md
├── PERFORMANCE_REPORT.md
├── UI_FINAL_REPORT.md
└── screenshots/
```

Update existing UI_UX_SPECIFICATION.md where necessary.

Avoid duplicated documentation.

Document any deviation from the approved design direction.

---

# 23. EXECUTION ORDER

Execute the modernization sequentially.

```text
Repository Audit
        ↓
Existing UI Screenshots
        ↓
UI.1 Design System
        ↓
UI.2 Component Library
        ↓
UI.3 Application Shell
        ↓
UI.4 Dashboard
        ↓
UI.5 HR and Compliance
        ↓
UI.6 Workforce Management
        ↓
UI.7 Billing, Notifications and Auth
        ↓
UI.8 Responsive Design and Accessibility
        ↓
Visual QA
        ↓
Functional Regression Testing
        ↓
Production Build
        ↓
UI_FINAL_REPORT.md
        ↓
Human Review
```

After every stage:

- Inspect the actual rendered interface.
- Run relevant tests.
- Fix introduced regressions.
- Update documentation.
- Record visual evidence.
- Record unresolved issues.
- Continue to the next stage when safe.

Do not stop after installing libraries or defining design tokens.

Complete the actual page redesigns.

If a critical issue prevents safe continuation, stop the affected work and document the blocker.

---

# 24. DEFINITION OF DONE

The UI modernization is complete only when:

- A centralized Staffora design system exists.
- Shared components follow consistent styling.
- The application shell is redesigned.
- Navigation is clear and responsive.
- The dashboard has meaningful visual hierarchy.
- Employee interfaces are modernized.
- Compliance workflows are clearly presented.
- Document interfaces are improved.
- Scheduling is professionally designed.
- Attendance interfaces are improved.
- Leave management is improved.
- Billing is professionally presented.
- Notifications are consistent.
- Settings are organized.
- Authentication screens are polished.
- Loading states are implemented.
- Empty states are implemented.
- Error states are implemented.
- Mobile and tablet layouts are verified.
- Accessibility checks are completed.
- Existing business functionality is preserved.
- Tenant isolation is preserved.
- Existing permissions are preserved.
- TypeScript typecheck passes.
- Lint passes.
- Frontend tests pass.
- Production build passes.
- Before-and-after visual evidence is available or its absence is explicitly documented.
- Remaining limitations are documented.

---

# 25. FINAL REPORT

Create:

`docs/ui-ux/UI_FINAL_REPORT.md`

Include:

1. Executive summary
2. Initial UI assessment
3. Design direction
4. Design system implementation
5. UI libraries installed
6. Dependencies removed
7. Component architecture
8. Application shell improvements
9. Dashboard improvements
10. Employee management improvements
11. Compliance improvements
12. Document management improvements
13. Scheduling improvements
14. Attendance improvements
15. Leave management improvements
16. Billing improvements
17. Notification improvements
18. Settings improvements
19. Authentication improvements
20. Responsive design results
21. Accessibility results
22. Visual QA results
23. Before-and-after screenshots
24. Performance measurements
25. Functional regression results
26. Typecheck results
27. Lint results
28. Build results
29. Files created
30. Files modified
31. Architectural decisions
32. Known limitations
33. Remaining design issues
34. Final design quality assessment
35. Client demonstration readiness

Include a page verification matrix:

| Page | Redesigned | Desktop Verified | Mobile Verified | Functional Tests | Status |
|---|---|---|---|---|---|

Use:

- PASS
- FAIL
- BLOCKED
- NOT TESTED
- NOT APPLICABLE

Do not mark partially verified screens as fully passed.

---

# 26. FINAL STOP CONDITION

After completing the modernization:

- Provide the final implementation summary.
- Provide before-and-after screenshots.
- Provide the final dependency list.
- Provide test and build results.
- Provide the final UI quality assessment.
- Identify all unresolved issues.
- Generate UI_FINAL_REPORT.md.
- Stop and wait for human review.

Do not automatically deploy to production.

Do not modify commercial pricing.

Do not expand backend functionality without approval.

Do not claim that the UI is complete without actual visual verification.

The final Staffora interface should feel like a mature, premium, carefully designed commercial HR SaaS platform.

Begin by inspecting the existing repository and capturing the current interface. Then implement the modernization sequentially.