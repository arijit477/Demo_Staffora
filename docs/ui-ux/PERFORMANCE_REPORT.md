# Performance Report

## 1. Production Build Measurements (`npm run build` / `tsc -b && vite build`)

Measured on Windows with Vite `v5.4.21` (`1754` modules transformed, build duration `6.43s`):

| Asset | Raw Size | Gzip Size | Notes |
| :--- | ---: | ---: | :--- |
| `dist/index.html` | `0.48 kB` | `0.33 kB` | Entry HTML |
| `dist/assets/index-D_a-90-t.css` | `25.67 kB` | `5.66 kB` | Tailwind + design tokens |
| `dist/assets/index-nvawRbQn.js` | `499.86 kB` | `146.39 kB` | Core app shell, router, query, auth |
| `dist/assets/EmployeeDirectoryPage-LfboQYqJ.js` | `56.55 kB` | `15.47 kB` | Lazy chunk (includes `@tanstack/react-table`) |
| `dist/assets/EmployeeProfilePage-CLSJWrAF.js` | `19.97 kB` | `5.24 kB` | Lazy chunk |
| `dist/assets/BillingPage-DuSD4aPA.js` | `9.97 kB` | `2.96 kB` | Lazy chunk |
| `dist/assets/SchedulePage-DoDZsLhE.js` | `8.39 kB` | `2.84 kB` | Lazy chunk |
| `dist/assets/AttendancePage-C8KFQmHp.js` | `6.39 kB` | `2.31 kB` | Lazy chunk |
| `dist/assets/LeaveManagementPage-OQPZGj3X.js` | `6.23 kB` | `2.13 kB` | Lazy chunk |
| `dist/assets/ComplianceDashboardPage-CgzeaVWc.js` | `3.72 kB` | `1.35 kB` | Lazy chunk |
| `dist/assets/WorkforceTimeEditor-DmGkFKEs.js` | `2.65 kB` | `1.11 kB` | Shared editor chunk |
| `dist/assets/ukDate-SwfgOfEA.js` | `1.00 kB` | `0.55 kB` | Shared UK date helpers |
| `dist/assets/QueryFeedback-BXqcA2Cy.js` | `0.41 kB` | `0.30 kB` | Shared feedback chunk |

## 2. Optimization Measures Implemented

- **Route-level code splitting**: Heavy feature pages (`EmployeeDirectoryPage`, `EmployeeProfilePage`, `BillingPage`, `ComplianceDashboardPage`, `SchedulePage`, `AttendancePage`, `LeaveManagementPage`) are lazy-loaded via `React.lazy` + `<Suspense>` in `AppRouter.tsx`.
- **Zero external font CDN requests**: Uses local/system `Inter` stack.
- **Minimal dependencies**: Avoided installing heavy chart/calendar libraries where native/CSS layouts (`DashboardOverviewPage` bars, `SchedulePage` CSS grid) met requirements cleanly.
- *Note: Lighthouse scores were not run in this environment.*
