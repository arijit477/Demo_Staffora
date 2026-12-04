import { CheckCircle2, XCircle } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';

export function BillingSuccessPage() {
  return (
    <Card className="mx-auto max-w-lg">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-emerald-700">
          <CheckCircle2 className="h-5 w-5" />
          <span>Checkout Completed</span>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4 text-sm text-slate-600">
        <p>
          Your checkout session was submitted. Subscription status updates automatically once
          verified via Stripe webhooks.
        </p>
        <Link
          to="/billing"
          className="inline-flex rounded bg-primary-600 px-3.5 py-2 text-xs font-medium text-white hover:bg-primary-700"
        >
          Return to Billing
        </Link>
      </CardContent>
    </Card>
  );
}

export function BillingCancelPage() {
  return (
    <Card className="mx-auto max-w-lg">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-amber-700">
          <XCircle className="h-5 w-5" />
          <span>Checkout Cancelled</span>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4 text-sm text-slate-600">
        <p>No payment was taken. Your existing subscription remains unchanged.</p>
        <Link
          to="/billing"
          className="inline-flex rounded border border-slate-300 px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          Back to Billing
        </Link>
      </CardContent>
    </Card>
  );
}
