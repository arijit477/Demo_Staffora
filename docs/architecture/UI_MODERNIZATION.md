# Staffora UI modernization

## UI.1 design audit

This inventory is based on the React route tree, its screen components and the shared shell. It records source-level findings. Browser checks with representative tenant data and roles belong in UI.8.

| Screen | Existing interface and modernization priority |
| --- | --- |
| `/login` | Single-card sign-in with password reveal and demo shortcuts. Review keyboard focus and narrow-screen shortcut layout in UI.7. |
| `/register` | Account form with password rules. Align field instructions, validation and submission feedback in UI.7. |
| `/onboarding` | Business setup form with two-column layout at wider widths. Review form grouping and validation in UI.7. |
| `/` | Business overview with summary cards and shortcuts. Prioritize time-sensitive work and keep links to underlying records in UI.4. |
| `/employees` | Searchable directory with a horizontally scrollable table. Provide a usable narrow-screen presentation in UI.5. |
| `/employees/new` | Multi-section employee form. Bring identity, employment and contact fields onto the shared form patterns in UI.5. |
| `/employees/:employeeId` | Employee details, right-to-work, visas and documents share a long view. Clarify section navigation and status hierarchy in UI.5. |
| `/compliance` | Status counts and compliance lists. Make urgent records and their next actions easier to locate in UI.5. |
| `/reminders` | Reminder list with record actions. Standardize status and action feedback in UI.5. |
| `/workforce` | Workforce overview with feature cards. Make operational entry points easier to scan in UI.6. |
| `/schedule` | Shift creation and rota actions. Review five-column form density and date navigation in UI.6. |
| `/attendance` | Clock actions and attendance records. Clarify the current clock state and approval actions in UI.6. |
| `/leave` | Leave balances, requests and review actions. Review five-column request form density and approval feedback in UI.6. |
| `/availability` | Availability entry and list. Clarify date and time controls and saved-state feedback in UI.6. |
| `/workforce-settings` | Policy settings in a multi-field form. Group related settings and make save feedback clear in UI.6. |
| `/billing` | Subscription summary, plan cards and usage details. Clarify the current plan and billing actions in UI.7. |
| `/billing/success` | Checkout submission confirmation. Preserve the distinction between submitted checkout and provider-confirmed subscription status in UI.7. |
| `/billing/cancel` | Cancelled checkout with a return link. Align with the shared feedback pattern in UI.7. |
| `/notifications` | Inbox with read-state actions. Improve unread emphasis and action feedback in UI.7. |
| `/notification-preferences` | Preference form. Clarify save state and preference groupings in UI.7. |
| `/business-settings` | Business details view. Align headings and definition lists with the settings layout in UI.7. |
| `/team` | Business memberships view. Improve role and member hierarchy in UI.7. |
| `/account` | Account details view. Align the structure with business settings in UI.7. |
| Fallback | Not-found screen. Apply shared recovery and navigation patterns in UI.2. |
| Foundation status | Source component outside the route tree. Reuse shared styles if this diagnostic view is exposed. |

The shell uses one permission-filtered list, a native business selector and a mobile overlay. UI.3 should preserve permission filtering and tenant selection while adding navigation groups, breadcrumbs and command search. Review drawer focus management, dismissal and overflow as part of the shell work.

## Visual foundation

The existing global stylesheet owns palette and font values. Tailwind makes semantic colours available to components and maps existing navy and teal utilities to the same brand values. Reuse the shared Card and Badge components so their colours follow the foundation.

| Role | Value |
| --- | --- |
| Canvas and surface | `#F8FAFC`, `#FFFFFF` |
| Foreground and secondary text | `#0F172A`, `#475569` |
| Surface border | `#E2E8F0` |
| Brand navy | `#0F2744` |
| Interactive teal and hover | `#0F766E`, `#115E59` |
| Keyboard focus | 2px outline with 2px offset, dark teal on light surfaces and light teal on navy |
| Status | Compliant, warning, critical and neutral each use foreground, background and border tokens with a readable text label |
| Typography | Inter when locally available, followed by system fonts. Page title 24px/32px, section title 18px/28px, card title 16px/24px, body 14px/20px and supporting text 12px/16px. |
| Spacing | Use Tailwind's 4px grid. Use 16px page padding on small screens and 24px at wider widths, with 16px or 24px between sections. |

## Stage checks

| Stage | Completion check |
| --- | --- |
| UI.1 | Route inventory and visual tokens are documented. Existing screens consume shared colours, title typography and keyboard focus styling. |
| UI.2 | Shared forms, tables, dialogs and feedback states replace repeated implementations where appropriate. Keyboard and screen-reader behavior is verified. |
| UI.3 | Shell, business selector, breadcrumbs and command palette work with existing permissions and business switching. |
| UI.4 | Dashboard and charts reflect available business data and link to actionable records. |
| UI.5 | Employee, document, contract and compliance workflows preserve permissions and existing submission behavior. |
| UI.6 | Scheduling, attendance, leave and calendar workflows remain usable on small and large screens. |
| UI.7 | Billing, settings, notifications, login and onboarding preserve their existing account and provider flows. |
| UI.8 | Verify keyboard navigation, contrast, mobile and desktop layouts, production build performance and critical end-to-end flows with fictional tenant data. |

## Phase 6.UI implementation

The phase brief supersedes the initial teal baseline. The frontend retains its feature boundaries. Shared controls live in components/ui, navigation in app/layouts, and route-specific visualizations alongside their feature. The review reports and fictional-data screenshots live under docs/ui-ux so engineering and visual evidence can be reviewed together.
