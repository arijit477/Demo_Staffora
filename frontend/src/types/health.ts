export interface HealthResponse {
  status: 'ok';
  application: string;
  version: string;
  environment: string;
}

export type BackendConnectionState =
  | { kind: 'loading' }
  | { kind: 'connected'; data: HealthResponse }
  | { kind: 'unavailable'; message: string }
  | { kind: 'timeout'; message: string }
  | { kind: 'unexpected'; message: string };
