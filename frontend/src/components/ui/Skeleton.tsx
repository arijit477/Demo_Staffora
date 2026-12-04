export function Skeleton({ label }: { label: string }) {
  return (
    <div role="status" className="space-y-3 rounded-xl border bg-surface p-5">
      <span className="sr-only">{label}</span>
      {['w-1/3', 'w-3/4', 'w-1/2'].map((width) => (
        <div
          key={width}
          aria-hidden="true"
          className={`h-3 rounded bg-slate-100 motion-safe:animate-pulse ${width}`}
        />
      ))}
    </div>
  );
}
