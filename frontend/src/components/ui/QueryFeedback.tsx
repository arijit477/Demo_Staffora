import type { ReactNode } from 'react';
import { Button } from './Button';
import { Loader } from './Loader';

interface Props {
  loading: boolean;
  failed: boolean;
  label: string;
  retry: () => void;
  children: ReactNode;
}
export function QueryFeedback({
  loading,
  failed,
  label,
  retry,
  children,
}: Props) {
  if (loading) return <Loader label={`Loading ${label}…`} />;
  if (failed)
    return (
      <div role="alert" className="flex flex-wrap items-center gap-3 text-sm">
        <p>Unable to load {label}.</p>
        <Button variant="outline" onClick={retry}>
          Try again
        </Button>
      </div>
    );
  return <>{children}</>;
}
