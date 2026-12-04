import { Link } from 'react-router-dom';

export function NotFoundPage() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center text-center">
      <p className="text-sm font-semibold uppercase tracking-wider text-primary-600">404</p>
      <h1 className="mt-2 text-page-title font-semibold text-foreground">Page not found</h1>
      <p className="mt-2 max-w-md text-sm text-slate-600">
        The requested route does not exist in this Phase 1 foundation shell.
      </p>
      <Link
        to="/"
        className="mt-5 rounded-md bg-navy px-4 py-2 text-sm font-medium text-white hover:bg-navy-700 focus:outline-none focus:ring-2 focus:ring-primary-600 focus:ring-offset-2"
      >
        Return to Foundation Status
      </Link>
    </div>
  );
}
