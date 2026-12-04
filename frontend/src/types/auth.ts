export interface MembershipSummary {
  membership_id: string;
  business_id: string;
  business_name: string;
  business_slug: string;
  role_code: string;
  role_name: string;
  permissions: string[];
  status: string;
}

export interface UserSummary {
  id: string;
  full_name: string;
  email: string;
  status: string;
  is_platform_admin: boolean;
  active_business_id: string | null;
  memberships: MembershipSummary[];
}

export interface AuthResponse {
  user: UserSummary;
  access_token: string;
  refresh_token: string;
  csrf_token: string;
  token_type: string;
}

export interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface BusinessCreatePayload {
  name: string;
  business_type: string;
  business_email: string;
  contact_number?: string;
  address_line_1: string;
  city?: string;
  postcode: string;
  country: string;
  timezone: string;
}

export interface BusinessResponse {
  id: string;
  name: string;
  slug: string;
  business_type: string;
  business_email: string;
  contact_number: string | null;
  address_line_1: string;
  city: string | null;
  postcode: string;
  country: string;
  timezone: string;
  status: string;
  role_code: string | null;
  created_at: string;
}

export interface BusinessSwitchResponse {
  active_business: BusinessResponse;
  role_code: string;
  role_name: string;
  permissions: string[];
  access_token: string;
}

export interface MembershipResponse {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  role_code: string;
  role_name: string;
  status: string;
}
