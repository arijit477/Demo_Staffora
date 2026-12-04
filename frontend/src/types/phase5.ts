export interface SubscriptionPlan {
  id: string;
  code: string;
  name: string;
  description: string | null;
  monthly_price_gbp: string;
  annual_price_gbp: string;
  currency: string;
  employee_limit: number;
  location_limit: number;
  feature_entitlements: Record<string, boolean>;
  stripe_product_id: string | null;
  stripe_monthly_price_id: string | null;
  stripe_annual_price_id: string | null;
  is_active: boolean;
  is_test_plan: boolean;
}

export interface BusinessSubscription {
  id: string;
  business_id: string;
  plan_id: string;
  plan_code: string;
  plan_name: string;
  status: string;
  billing_interval: string;
  current_period_start: string | null;
  current_period_end: string | null;
  cancel_at_period_end: boolean;
  cancelled_at: string | null;
  employee_limit: number;
  location_limit: number;
  feature_entitlements: Record<string, boolean>;
  is_test_mode: boolean;
}

export interface CheckoutSessionResponse {
  checkout_session_id: string;
  checkout_url: string;
  stripe_customer_id: string;
  mode: 'stripe' | 'test_mock';
}

export interface BillingPortalResponse {
  portal_url: string;
  mode: 'stripe' | 'test_mock';
}

export interface BillingInvoice {
  id: string;
  stripe_invoice_id: string;
  invoice_number: string | null;
  status: string;
  amount_due_pence: number;
  amount_paid_pence: number;
  currency: string;
  hosted_invoice_url: string | null;
  invoice_pdf_url: string | null;
  period_start: string | null;
  period_end: string | null;
  paid_at: string | null;
  created_at: string;
}

export interface SubscriptionHistoryItem {
  id: string;
  action: string;
  previous_status: string | null;
  new_status: string | null;
  previous_plan_code: string | null;
  new_plan_code: string | null;
  source: string;
  notes: string | null;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  business_id: string;
  recipient_user_id: string;
  notification_type: string;
  category: string;
  title: string;
  message: string;
  related_entity_type: string | null;
  related_entity_id: string | null;
  is_read: boolean;
  read_at: string | null;
  created_at: string;
}

export interface NotificationListResponse {
  items: NotificationItem[];
  total: number;
  page: number;
  page_size: number;
  unread_count: number;
}

export interface NotificationPreference {
  id: string;
  business_id: string;
  user_id: string;
  email_enabled: boolean;
  sms_enabled: boolean;
  in_app_enabled: boolean;
  sms_opted_out: boolean;
  sms_opted_out_at: string | null;
  phone_verified: boolean;
  category_preferences: Record<string, boolean>;
  quiet_hours_start: string | null;
  quiet_hours_end: string | null;
}
