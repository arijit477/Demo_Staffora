import { apiGet, apiPost } from '@/services/apiClient';
import type {
  BillingInvoice,
  BillingPortalResponse,
  BusinessSubscription,
  CheckoutSessionResponse,
  SubscriptionHistoryItem,
  SubscriptionPlan,
} from '@/types/phase5';

export function listPlans(): Promise<SubscriptionPlan[]> {
  return apiGet('/billing/plans');
}

export function getSubscription(): Promise<BusinessSubscription> {
  return apiGet('/billing/subscription');
}

export function startCheckout(payload: {
  plan_code: string;
  billing_interval: 'monthly' | 'annual';
}): Promise<CheckoutSessionResponse> {
  return apiPost('/billing/checkout', payload);
}

export function openBillingPortal(): Promise<BillingPortalResponse> {
  return apiPost('/billing/portal', {});
}

export function changePlan(payload: {
  plan_code: string;
  billing_interval: 'monthly' | 'annual';
}): Promise<BusinessSubscription> {
  return apiPost('/billing/subscription/change', payload);
}

export function cancelSubscription(payload: {
  at_period_end: boolean;
  reason?: string;
}): Promise<BusinessSubscription> {
  return apiPost('/billing/subscription/cancel', payload);
}

export function reactivateSubscription(): Promise<BusinessSubscription> {
  return apiPost('/billing/subscription/reactivate', {});
}

export function listInvoices(): Promise<BillingInvoice[]> {
  return apiGet('/billing/invoices');
}

export function listBillingHistory(): Promise<SubscriptionHistoryItem[]> {
  return apiGet('/billing/history');
}
