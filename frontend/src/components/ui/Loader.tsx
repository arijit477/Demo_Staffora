import { ShieldCheck } from 'lucide-react';

interface LoaderProps {
  label: string;
  fullPage?: boolean;
}

export function Loader({ label, fullPage = false }: LoaderProps) {
  return (
    <div
      role="status"
      className={fullPage
        ? 'flex min-h-screen flex-col items-center justify-center gap-4 bg-canvas'
        : 'inline-flex items-center gap-2.5 align-middle'}
    >
      <span
        aria-hidden="true"
        className={fullPage ? 'relative grid h-14 w-14 place-items-center' : 'relative h-5 w-5 shrink-0'}
      >
        <span className="absolute inset-0 rounded-full border-2 border-primary-100 border-r-primary-600 border-t-primary-600 motion-safe:animate-spin" />
        {fullPage && <ShieldCheck className="h-6 w-6 text-primary-700" />}
      </span>
      <span className="text-sm font-medium text-muted-foreground">{label}</span>
    </div>
  );
}
