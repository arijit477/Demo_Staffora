import { Loader } from '@/components/ui/Loader';
import { useQuery } from '@tanstack/react-query';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { listBusinessMemberships } from '@/services/businessApi';
import { useAuthStore } from '@/stores/authStore';

export function TeamMembershipsPage() {
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const canReadMemberships = activeMembership?.permissions.includes('membership.read') ?? false;
  const businessId = activeMembership?.business_id;

  const { data: memberships, isLoading } = useQuery({
    queryKey: ['business-memberships', businessId],
    queryFn: () => listBusinessMemberships(businessId!),
    enabled: Boolean(businessId && canReadMemberships),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-page-title font-semibold tracking-tight text-foreground">
          Team &amp; Memberships
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Tenant-scoped memberships and role assignments.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Members</CardTitle>
        </CardHeader>
        <CardContent>
          {!canReadMemberships ? (
            <p>You do not have permission to view team memberships in this business.</p>
          ) : isLoading ? (
            <Loader label="Loading memberships…" />
          ) : memberships && memberships.length > 0 ? (
            <ul className="divide-y divide-slate-100">
              {memberships.map((m) => (
                <li key={m.id} className="flex items-center justify-between py-3">
                  <div>
                    <p className="font-medium text-slate-900">{m.full_name}</p>
                    <p className="text-xs text-slate-500">{m.email}</p>
                  </div>
                  <Badge variant="neutral">{m.role_name}</Badge>
                </li>
              ))}
            </ul>
          ) : (
            <p>No memberships found.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
