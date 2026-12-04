import { toast } from 'sonner';
import { useState } from 'react';
import { useAuthStore } from '@/stores/authStore';

export function BusinessSelector() {
  const user = useAuthStore((s) => s.user);
  const switchBusiness = useAuthStore((s) => s.switchBusiness);
  const [isSwitching, setIsSwitching] = useState(false);

  if (!user || user.memberships.length === 0) {
    return null;
  }

  const activeId = user.active_business_id;

  const handleChange = async (businessId: string) => {
    if (!businessId || businessId === activeId) return;
    setIsSwitching(true);
    try {
      await switchBusiness(businessId);
    } catch {
      toast.error('Unable to switch business. Please try again.');
    } finally {
      setIsSwitching(false);
    }
  };

  return (
    <div className="flex min-w-0 items-center gap-2">
      <span
        aria-hidden="true"
        className="hidden size-8 shrink-0 place-items-center rounded-md border bg-primary-50 text-xs font-semibold text-primary-700 sm:grid"
      >
        {user.memberships
          .find((m) => m.business_id === activeId)
          ?.business_name.split(/\s+/)
          .slice(0, 2)
          .map((word) => word[0])
          .join('')}
      </span>
      <label htmlFor="business-selector" className="sr-only">
        Active business
      </label>
      <select
        id="business-selector"
        aria-label="Active business"
        disabled={isSwitching}
        value={activeId ?? ''}
        onChange={(e) => void handleChange(e.target.value)}
        className="w-full truncate rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-800 shadow-sm focus:border-primary-600 focus:outline-none focus:ring-2 focus:ring-primary-600/30 disabled:opacity-60"
      >
        {!activeId && <option value="">Select a business...</option>}
        {user.memberships.map((m) => (
          <option key={m.business_id} value={m.business_id}>
            {m.business_name} ({m.role_name})
          </option>
        ))}
      </select>
    </div>
  );
}
