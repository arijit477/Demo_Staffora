import { useQuery } from '@tanstack/react-query';
import { AlertTriangle, CheckCircle2, Clock, RefreshCw, ServerOff } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { ApiClientError, fetchBackendHealth, getApiBaseUrl } from '@/services/apiClient';
import type { BackendConnectionState } from '@/types/health';

function resolveConnectionState(
  isLoading: boolean,
  data: Awaited<ReturnType<typeof fetchBackendHealth>> | undefined,
  error: unknown
): BackendConnectionState {
  if (isLoading) {
    return { kind: 'loading' };
  }
  if (data) {
    return { kind: 'connected', data };
  }
  if (error instanceof ApiClientError) {
    const kind = error.kind === 'http' ? 'unexpected' : error.kind;
    return { kind, message: error.message };
  }
  return { kind: 'unexpected', message: 'Unexpected error checking backend health.' };
}

export function FoundationStatusPage() {
  const { data, error, isLoading, isFetching, refetch } = useQuery({
    queryKey: ['backend-health'],
    queryFn: fetchBackendHealth,
  });

  const state = resolveConnectionState(isLoading, data, error);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-page-title font-semibold tracking-tight text-foreground">
            Staffora Foundation
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Phase 1 design system and API connectivity verification shell.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void refetch()}
          disabled={isFetching}
          className="inline-flex items-center gap-2 self-start rounded-md bg-primary-600 px-3.5 py-2 text-sm font-medium text-white shadow-sm hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-600 focus:ring-offset-2 disabled:opacity-60"
        >
          <RefreshCw className={`h-4 w-4 ${isFetching ? 'animate-spin' : ''}`} aria-hidden="true" />
          <span>Check API Health</span>
        </button>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <CardTitle>Backend API Status</CardTitle>
            {state.kind === 'loading' && (
              <Badge variant="neutral">
                <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                Checking
              </Badge>
            )}
            {state.kind === 'connected' && (
              <Badge variant="compliant">
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                Connected
              </Badge>
            )}
            {state.kind === 'unavailable' && (
              <Badge variant="critical">
                <ServerOff className="h-3.5 w-3.5" aria-hidden="true" />
                Unavailable
              </Badge>
            )}
            {(state.kind === 'timeout' || state.kind === 'unexpected') && (
              <Badge variant="warning">
                <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
                {state.kind === 'timeout' ? 'Timeout' : 'Unexpected Response'}
              </Badge>
            )}
          </CardHeader>
          <CardContent className="space-y-3">
            <p className="text-xs text-slate-500">
              Endpoint: <code className="rounded bg-slate-100 px-1.5 py-0.5">{getApiBaseUrl()}/health</code>
            </p>
            {state.kind === 'loading' && <p>Contacting Staffora backend service...</p>}
            {state.kind === 'connected' && (
              <dl className="grid grid-cols-2 gap-2 rounded-md border border-slate-100 bg-slate-50 p-3 text-xs">
                <div>
                  <dt className="text-slate-500">Application</dt>
                  <dd className="font-medium text-slate-900">{state.data.application}</dd>
                </div>
                <div>
                  <dt className="text-slate-500">Version</dt>
                  <dd className="font-medium tabular-nums text-slate-900">{state.data.version}</dd>
                </div>
                <div>
                  <dt className="text-slate-500">Environment</dt>
                  <dd className="font-medium text-slate-900">{state.data.environment}</dd>
                </div>
                <div>
                  <dt className="text-slate-500">Status</dt>
                  <dd className="font-medium uppercase text-emerald-700">{state.data.status}</dd>
                </div>
              </dl>
            )}
            {(state.kind === 'unavailable' ||
              state.kind === 'timeout' ||
              state.kind === 'unexpected') && (
              <p className="rounded-md border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                {state.message}
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Design System Tokens</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <p>
              Deep Navy structural shell, Teal interactive accents, and accessible semantic status
              indicators.
            </p>
            <div className="flex flex-wrap gap-2">
              <Badge variant="compliant">Compliant</Badge>
              <Badge variant="warning">Expiring Soon</Badge>
              <Badge variant="critical">Action Required</Badge>
              <Badge variant="neutral">Draft</Badge>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
