import { apiGet, apiPatch, apiPost } from '@/services/apiClient';
import type {
  BusinessCreatePayload,
  BusinessResponse,
  BusinessSwitchResponse,
  MembershipResponse,
} from '@/types/auth';

export async function createBusiness(payload: BusinessCreatePayload): Promise<BusinessResponse> {
  return apiPost<BusinessResponse>('/businesses', payload);
}

export async function listMyBusinesses(): Promise<BusinessResponse[]> {
  return apiGet<BusinessResponse[]>('/businesses');
}

export async function getBusinessDetails(businessId: string): Promise<BusinessResponse> {
  return apiGet<BusinessResponse>(`/businesses/${businessId}`);
}

export async function updateBusinessDetails(
  businessId: string,
  payload: Partial<BusinessCreatePayload>
): Promise<BusinessResponse> {
  return apiPatch<BusinessResponse>(`/businesses/${businessId}`, payload);
}

export async function switchActiveBusiness(businessId: string): Promise<BusinessSwitchResponse> {
  return apiPost<BusinessSwitchResponse>(`/businesses/${businessId}/switch`);
}

export async function listBusinessMemberships(businessId: string): Promise<MembershipResponse[]> {
  return apiGet<MembershipResponse[]>(`/businesses/${businessId}/memberships`);
}
