import { createRequire } from 'node:module';
import { mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';

const require = createRequire(
  new URL('../../frontend/package.json', import.meta.url)
);
const { chromium } = require('@playwright/test');
const AxeBuilder = require('@axe-core/playwright').default;
const stage = process.argv[2];
if (!['before', 'after'].includes(stage)) throw Error('Choose before or after');
const browser = await chromium.launch({ channel: 'chrome' });
const employee = {
  id: 'sample',
  first_name: 'Robin',
  last_name: 'Vale',
  status: 'active',
  employee_code: 'FS001',
  job_title: 'Supervisor',
  email: 'robin@example.test',
};
const business = {
  name: 'Fern Street Studio',
  business_type: 'Salon',
  postcode: 'Fictional',
  country: 'UK',
  timezone: 'Europe/London',
};
const permissions = [
  'employee.read',
  'employee.update',
  'attendance.read',
  'attendance.clock',
  'schedule.create',
  'schedule.publish',
  'leave.read',
  'leave.create',
  'contract.read',
  'document.read',
  'compliance.read',
  'notification.read',
  'billing.read',
  'membership.read',
  'reminder.read',
];
const fixtures = {
  '/workforce/settings': {default_timezone:'Europe/London',max_weekly_hours:'48',late_grace_minutes:5},
  '/notifications/preferences': {email_enabled:true,in_app_enabled:true,sms_opted_out:true,sms_enabled:false},
  '/auth/me': {
    id: 'review',
    full_name: 'Robin Vale',
    email: employee.email,
    active_business_id: 'studio',
    memberships: [
      {
        business_id: 'studio',
        business_name: business.name,
        role_name: 'Business Admin',
        permissions,
      },
    ],
  },
  '/employees': { items: [employee], total: 1, page: 1, page_size: 15 },
  '/employees/sample': employee,
  '/businesses/studio': business,
  '/billing/subscription': {
    status: 'active',
    plan_name: 'Studio test plan',
    billing_interval: 'monthly',
    employee_limit: 20,
    location_limit: 2,
    is_test_mode: true,
  },
  '/dashboard/hr-overview': {
    total_employees: 8,
    active_employees: 6,
    on_leave_employees: 1,
    draft_employees: 1,
    contracts_expiring_soon: 1,
    expired_contracts: 0,
    rtw_follow_ups_due: 1,
    visas_expiring_soon: 2,
    expired_compliance_records: 1,
    documents_requiring_review: 3,
    pending_reminders: 4,
    overdue_reminders: 1,
  },
  '/attendance/dashboard': {
    scheduled_today: 6,
    clocked_in: 4,
    on_break: 1,
    late_arrivals: 0,
    missing_clock_ins: 1,
    completed_shifts: 1,
    incomplete_records: 0,
    pending_review: 1,
  },
  '/leave/overview': {
    pending_requests: 2,
    approved_today: 1,
    upcoming_approved: 2,
  },
  '/notifications/unread-count': { unread_count: 0 },
  '/notifications': { items: [], total: 0, page: 1, page_size: 20 },
  '/compliance/overview': {
    urgent: [],
    upcoming: [],
    attention_required: [],
    planned: [],
    recent_activity: [],
  },
};
const extended = process.argv.includes('--extended');
const paths = extended ? ['employees/new','account','team','workforce','workforce-settings','availability','notification-preferences','reminders','billing/cancel','billing/success','missing-page','schedule','attendance','documents','employees/sample'] : [
  'login',
  'register',
  'onboarding',
  '',
  'employees',
  'employees/sample',
  'documents',
  'compliance',
  'schedule',
  'attendance',
  'leave',
  'billing',
  'notifications',
  'business-settings',
  'navigation',
];
try {
  for (const width of extended ? [390,1440] : stage === 'before'
    ? [390, 768, 1440]
    : [360, 390, 768, 1024, 1280, 1440, 1920]) {
    const context = await browser.newContext({
      viewport: { width, height: 900 },
      timezoneId: 'Europe/London',
    });
    await context.route('**/api/v1/**', (route) => {
      const path = new URL(route.request().url()).pathname.replace(
        '/api/v1',
        ''
      );
      if (extended && path==='/schedules/week') {
        const day = new URL(route.request().url()).searchParams.get('week_start');
        return route.fulfill({json:[{id:'draft',employee_id:'sample',employee_name:'Robin Vale',role_label:'Reception',starts_at:day+'T09:00:00Z',ends_at:day+'T17:00:00Z',status:'draft'}]});
      }
      if (extended && path==='/attendance') return route.fulfill({json:[{id:'clock',employee_name:'Robin Vale',clock_in_at:'2026-12-01T08:00:00Z',clock_out_at:'2026-12-01T16:00:00Z',status:'completed',breaks:[],corrections:[]}]});
      if (extended && path.endsWith('/documents')) return route.fulfill({json:[{id:'file',title:'Training checklist',original_filename:'training.txt',current_version:1,created_at:'2026-12-01',category:'training_certificate',status:'active',versions:[]}]});
      return route.fulfill({ json: fixtures[path] ?? [] });
    });
    if (extended) permissions.push('schedule.update','attendance.correct');
    const page = await context.newPage();
    page.on('pageerror', (error) => {
      console.error('PAGE ERROR', page.url(), error.message);
      process.exitCode = 1;
    });
    for (const name of paths) {
      if (name === 'navigation' && width >= 1024) continue;
      await page.goto(
        (stage === 'after'
          ? (process.env.AFTER_URL ?? 'http://127.0.0.1:5187/')
          : (process.env.BEFORE_URL ?? 'http://127.0.0.1:5186/')) +
          ({ documents: 'employees/sample', navigation: '' }[name] ?? name)
      );
      await page.waitForLoadState('networkidle');
      if (name === 'documents')
        await page
          .getByRole('button', { name: 'Documents', exact: true })
          .click();
      if (name === 'navigation')
        await page.getByRole('button', { name: /open navigation/i }).click();
      if (extended && ['schedule','attendance','employees/sample'].includes(name)) {
        const button = {schedule:'Edit shift',attendance:'Correct times','employees/sample':'Edit employee'}[name];
        await page.getByRole('button',{name:button,exact:true}).click();
        await page.getByRole('dialog').waitFor();
        await page.keyboard.press('Escape');
        await page.getByRole('dialog').waitFor({state:'detached'});
      }
      if (extended && name==='documents') {
        await page.getByRole('searchbox',{name:'Search documents'}).fill('unknown');
        await page.getByText('No matching documents.').waitFor();
        await page.getByRole('searchbox',{name:'Search documents'}).fill('');
      }
      if (stage === 'after' && name === '' && width === 1440) {
        await page.getByRole('heading', { name: 'Business overview' }).click();
        await page.keyboard.press('Control+k');
        await page
          .getByPlaceholder('Find a page or action…')
          .fill('Add employee');
        await page.keyboard.press('Enter');
        await page
          .getByRole('heading', { name: 'Add Employee', exact: true })
          .waitFor();
        await page.goBack();
        await page
          .getByRole('heading', { name: 'Business overview' })
          .waitFor();
      }
      if (
        await page.evaluate(
          () => document.documentElement.scrollWidth > innerWidth
        )
      )
        console.log('OVERFLOW', width, name);
      if ([390, 768, 1440].includes(width)) {
        const dir = resolve('docs/ui-ux/screenshots', extended ? 'workflows' : stage, String(width));
        await mkdir(dir, { recursive: true });
        await page.screenshot({
          path: resolve(
            dir,
            (name || 'overview').replaceAll('/', '-') + '.png'
          ),
        });
      }
      if (stage === 'after' && width === 1440) {
        const result = await new AxeBuilder({ page })
          .withTags(['wcag2a', 'wcag2aa', 'wcag21aa'])
          .analyze();
        for (const issue of result.violations)
          console.log(
            'AXE',
            name,
            issue.id,
            issue.nodes.map((n) => n.target).join(' ')
          );
      }
    }
    await context.close();
    console.log(stage, width, 'reviewed');
  }
} finally {
  await browser.close();
}
