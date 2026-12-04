# Staffora Component Library (Stage UI.2)

Shared UI primitives live in `frontend/src/components/ui/` and utilities in `frontend/src/utils/`.

## 1. Core Primitives

| Component | File | Responsibilities |
| :--- | :--- | :--- |
| `Button` | `frontend/src/components/ui/Button.tsx` | `cva` variants (`primary`, `secondary`, `outline`, `ghost`, `destructive`, `link`), `min-h-10`, `pending` (`aria-busy` + disabled), `motion-safe:transition-colors`. |
| `Card`, `CardHeader`, `CardTitle`, `CardContent` | `frontend/src/components/ui/Card.tsx` | 1px `border-surface-border`, `rounded-xl`, `bg-surface`, `min-w-0` to prevent flex/grid overflow. |
| `Badge` | `frontend/src/components/ui/Badge.tsx` | Semantic status pills (`compliant`, `warning`, `critical`, `neutral`) using design tokens. |
| `Modal` | `frontend/src/components/ui/Modal.tsx` | Native `<dialog>` via `showModal()`/`close()` with backdrop click, `Escape` cancellation, and `drawer` mode (`w-72 max-w-[90vw] h-dvh`). |
| `QueryFeedback` | `frontend/src/components/ui/QueryFeedback.tsx` | Standardized loading (`Loader`), `role="alert"` error state, and `Try again` retry button. |
| `Skeleton` | `frontend/src/components/ui/Skeleton.tsx` | `role="status"` layout placeholder with `sr-only` label and `motion-safe:animate-pulse`. |
| `Loader` | `frontend/src/components/ui/Loader.tsx` | Inline accessible loading indicator. |

## 2. Supporting Libraries & Utilities

- **Toast notifications**: `sonner` (`<Toaster />` mounted in `AppProviders.tsx`).
- **Command palette**: `cmdk` integrated inside `Modal` in `AppShell.tsx`.
- **Data tables**: `@tanstack/react-table` used in `EmployeeDirectoryPage.tsx` for column visibility and structured row state.
- **Form validation & unsaved changes**: `react-hook-form` + `zod` + `useUnsavedChanges` (`frontend/src/utils/useUnsavedChanges.ts`).
- **UK date/time formatting**: `frontend/src/utils/ukDate.ts` (`Europe/London` timezone, `DD/MM/YYYY` and 24-hour time formatting, DST-safe `londonInstant`).
