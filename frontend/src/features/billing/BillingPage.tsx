import { Modal } from '@/components/ui/Modal';
import { Button } from '@/components/ui/Button';
import { displayDate } from '@/utils/ukDate';
import { Loader } from '@/components/ui/Loader';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CreditCard, ExternalLink, ShieldCheck } from 'lucide-react';
import { useState } from 'react';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { ApiClientError } from '@/services/apiClient';
import {
  cancelSubscription,
  changePlan,
  getSubscription,
  listBillingHistory,
  listInvoices,
  listPlans,
  openBillingPortal,
  reactivateSubscription,
  startCheckout,
} from '@/services/billingApi';
import { useAuthStore } from '@/stores/authStore';

export function BillingPage() {
  const queryClient = useQueryClient();
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const perms = new Set(activeMembership?.permissions ?? []);
  const canManage = perms.has('billing.manage');

  const [confirmCancel, setConfirmCancel] = useState(false);
  const [interval, setInterval] = useState<'monthly' | 'annual'>('monthly');
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const {
    data: subscription,
    isLoading: subLoading,
    isError: subscriptionFailed,
    refetch: retrySubscription,
  } = useQuery({
    queryKey: ['billing-subscription'],
    queryFn: getSubscription,
  });
  const { data: plans } = useQuery({
    queryKey: ['billing-plans'],
    queryFn: listPlans,
  });
  const { data: invoices } = useQuery({
    queryKey: ['billing-invoices'],
    queryFn: listInvoices,
  });
  const { data: history } = useQuery({
    queryKey: ['billing-history'],
    queryFn: listBillingHistory,
  });

  const checkoutMutation = useMutation({
    mutationFn: (planCode: string) =>
      startCheckout({ plan_code: planCode, billing_interval: interval }),
    onSuccess: (res) => {
      setErrorMsg(null);
      if (res.mode === 'stripe') {
        window.location.assign(res.checkout_url);
      } else {
        setStatusMessage(
          `Test checkout session created (${res.checkout_session_id}).`
        );
      }
    },
    onError: (err) => {
      setErrorMsg(
        err instanceof ApiClientError
          ? err.message
          : 'Unable to start checkout.'
      );
    },
  });

  const changePlanMutation = useMutation({
    mutationFn: (planCode: string) =>
      changePlan({ plan_code: planCode, billing_interval: interval }),
    onSuccess: () => {
      setErrorMsg(null);
      setStatusMessage('Subscription plan updated.');
      void queryClient.invalidateQueries({
        queryKey: ['billing-subscription'],
      });
      void queryClient.invalidateQueries({ queryKey: ['billing-history'] });
    },
    onError: (err) => {
      setErrorMsg(
        err instanceof ApiClientError ? err.message : 'Unable to change plan.'
      );
    },
  });

  const cancelMutation = useMutation({
    onError: () =>
      setErrorMsg('Unable to schedule cancellation. Please try again.'),
    mutationFn: () => cancelSubscription({ at_period_end: true }),
    onSuccess: () => {
      setErrorMsg(null);
      setStatusMessage(
        'Subscription scheduled for cancellation at period end.'
      );
      void queryClient.invalidateQueries({
        queryKey: ['billing-subscription'],
      });
      void queryClient.invalidateQueries({ queryKey: ['billing-history'] });
    },
  });

  const reactivateMutation = useMutation({
    mutationFn: () => reactivateSubscription(),
    onSuccess: () => {
      setErrorMsg(null);
      setStatusMessage('Subscription reactivated.');
      void queryClient.invalidateQueries({
        queryKey: ['billing-subscription'],
      });
      void queryClient.invalidateQueries({ queryKey: ['billing-history'] });
    },
  });

  const portalMutation = useMutation({
    mutationFn: () => openBillingPortal(),
    onSuccess: (res) => {
      if (res.mode === 'stripe') {
        window.location.assign(res.portal_url);
      } else {
        setStatusMessage(`Test billing portal URL ready (${res.portal_url}).`);
      }
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-page-title font-semibold tracking-tight text-foreground">
            Billing &amp; Subscription
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Manage your business plan, Stripe-hosted checkout, and invoice
            history.
          </p>
        </div>
        {canManage && (
          <button
            type="button"
            onClick={() => portalMutation.mutate()}
            className="inline-flex items-center gap-1.5 rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <ExternalLink className="h-3.5 w-3.5" />
            <span>Open Billing Portal</span>
          </button>
        )}
      </div>

      {confirmCancel && (
        <Modal
          label="Cancel subscription"
          onClose={() => setConfirmCancel(false)}
        >
          <div className="space-y-4 p-5">
            <h2 className="text-lg font-semibold">
              Cancel at the end of this billing period?
            </h2>
            <p className="text-sm">
              Your plan stays active until the current period ends.
            </p>
            <div className="flex gap-2">
              <Button variant="outline" onClick={() => setConfirmCancel(false)}>
                Keep subscription
              </Button>
              <Button
                variant="destructive"
                onClick={() => {
                  setConfirmCancel(false);
                  cancelMutation.mutate();
                }}
              >
                Confirm cancellation
              </Button>
            </div>
          </div>
        </Modal>
      )}
      {statusMessage && (
        <div className="rounded-md border border-primary-200 bg-primary-50 px-4 py-2.5 text-sm text-primary-800">
          {statusMessage}
        </div>
      )}
      {errorMsg && (
        <div
          role="alert"
          className="rounded-md border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm text-rose-800"
        >
          {errorMsg}
        </div>
      )}

      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0">
          <CardTitle className="flex items-center gap-2">
            <CreditCard className="h-4 w-4 text-primary-700" />
            <span>Current Subscription</span>
          </CardTitle>
          {subscription && (
            <Badge
              variant={
                subscription.status === 'active' ? 'compliant' : 'neutral'
              }
            >
              {subscription.status}
            </Badge>
          )}
        </CardHeader>
        <CardContent>
          {subLoading ? (
            <Loader label="Loading subscription…" />
          ) : subscriptionFailed ? (
            <p role="alert">
              Unable to load subscription.{' '}
              <button
                className="underline"
                onClick={() => void retrySubscription()}
              >
                Retry
              </button>
            </p>
          ) : subscription ? (
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="space-y-1 text-sm">
                <p className="font-semibold text-slate-900">
                  <span className="text-2xl tracking-tight">
                    {subscription.plan_name}
                  </span>{' '}
                  <span className="text-sm font-normal text-muted-foreground">
                    / {subscription.billing_interval}
                  </span>
                </p>
                <p className="text-xs text-slate-500">
                  Plan allowance: up to {subscription.employee_limit} employees
                  · {subscription.location_limit} locations
                </p>
                {subscription.current_period_end && (
                  <p>
                    Current period ends{' '}
                    {displayDate(subscription.current_period_end)}
                  </p>
                )}
                {subscription.is_test_mode && (
                  <p className="inline-flex items-center gap-1 text-xs text-amber-700">
                    <ShieldCheck className="h-3.5 w-3.5" />
                    Test mode active — commercial pricing pending production
                    approval.
                  </p>
                )}
                {subscription.cancel_at_period_end && (
                  <p className="text-xs font-medium text-amber-700">
                    Scheduled to cancel at period end.
                  </p>
                )}
              </div>
              {canManage && (
                <div className="flex gap-2">
                  {subscription.cancel_at_period_end ? (
                    <button
                      type="button"
                      onClick={() => reactivateMutation.mutate()}
                      className="rounded bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700"
                    >
                      Reactivate Subscription
                    </button>
                  ) : (
                    subscription.status !== 'cancelled' && (
                      <button
                        type="button"
                        onClick={() => setConfirmCancel(true)}
                        className="rounded border border-rose-300 px-3 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-50"
                      >
                        Cancel at Period End
                      </button>
                    )
                  )}
                </div>
              )}
            </div>
          ) : null}
        </CardContent>
      </Card>

      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-slate-900">
            Available Plans
          </h2>
          <div className="inline-flex rounded border border-slate-300 bg-white p-0.5 text-xs">
            <button
              type="button"
              onClick={() => setInterval('monthly')}
              className={`rounded px-2.5 py-1 font-medium ${
                interval === 'monthly'
                  ? 'bg-slate-900 text-white'
                  : 'text-slate-600'
              }`}
            >
              Monthly
            </button>
            <button
              type="button"
              onClick={() => setInterval('annual')}
              className={`rounded px-2.5 py-1 font-medium ${
                interval === 'annual'
                  ? 'bg-slate-900 text-white'
                  : 'text-slate-600'
              }`}
            >
              Annual
            </button>
          </div>
        </div>

        {plans?.length === 0 && (
          <p className="rounded-lg border bg-white p-4 text-sm">
            No plans are available.
          </p>
        )}
        <div className="grid gap-4 md:grid-cols-3">
          {plans?.map((plan) => {
            const isCurrent = subscription?.plan_code === plan.code;
            const price =
              interval === 'annual'
                ? plan.annual_price_gbp
                : plan.monthly_price_gbp;
            return (
              <Card
                key={plan.id}
                className={
                  isCurrent ? 'border-primary-500 ring-1 ring-primary-500' : ''
                }
              >
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle>{plan.name}</CardTitle>
                    {plan.is_test_plan && <Badge variant="neutral">Test</Badge>}
                  </div>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-2xl font-semibold tabular-nums text-slate-900">
                    £{price}
                    <span className="text-xs font-normal text-slate-500">
                      /{interval}
                    </span>
                  </p>
                  <p className="text-xs text-slate-600">{plan.description}</p>
                  <ul className="space-y-1 text-xs text-slate-600">
                    <li>Up to {plan.employee_limit} employees</li>
                    <li>Up to {plan.location_limit} locations</li>
                  </ul>
                  {canManage && (
                    <div className="flex gap-2 pt-2">
                      <button
                        type="button"
                        disabled={
                          checkoutMutation.isPending ||
                          changePlanMutation.isPending
                        }
                        onClick={() => checkoutMutation.mutate(plan.code)}
                        className="flex-1 rounded bg-primary-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-700"
                      >
                        Start Checkout
                      </button>
                      {!isCurrent && (
                        <button
                          type="button"
                          disabled={
                            checkoutMutation.isPending ||
                            changePlanMutation.isPending
                          }
                          onClick={() => changePlanMutation.mutate(plan.code)}
                          className="rounded border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                        >
                          Switch
                        </button>
                      )}
                    </div>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Invoice History</CardTitle>
          </CardHeader>
          <CardContent>
            {!invoices || invoices.length === 0 ? (
              <p className="text-sm text-slate-500">
                No invoices recorded yet.
              </p>
            ) : (
              <ul className="divide-y divide-slate-100 text-xs">
                {invoices.map((inv) => (
                  <li
                    key={inv.id}
                    className="flex items-center justify-between py-2.5"
                  >
                    <div>
                      <p className="font-medium text-slate-900">
                        {inv.invoice_number ?? inv.stripe_invoice_id}
                      </p>
                      <p className="text-slate-500">
                        £{(inv.amount_paid_pence / 100).toFixed(2)}{' '}
                        {inv.currency}
                      </p>
                    </div>
                    <Badge
                      variant={inv.status === 'paid' ? 'compliant' : 'warning'}
                    >
                      {inv.status}
                    </Badge>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Subscription History</CardTitle>
          </CardHeader>
          <CardContent>
            {!history || history.length === 0 ? (
              <p className="text-sm text-slate-500">
                No subscription events yet.
              </p>
            ) : (
              <ul className="divide-y divide-slate-100 text-xs">
                {history.map((h) => (
                  <li key={h.id} className="py-2.5">
                    <div className="flex items-center justify-between">
                      <span className="font-medium text-slate-900">
                        {h.action}
                      </span>
                      <span className="text-slate-400">
                        {new Date(h.created_at).toLocaleDateString()}
                      </span>
                    </div>
                    {h.notes && (
                      <p className="mt-0.5 text-slate-500">{h.notes}</p>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
