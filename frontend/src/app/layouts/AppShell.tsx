import { Command } from 'cmdk';
import { NotificationPanel } from '@/features/notifications/NotificationPanel';
import { useQuery } from '@tanstack/react-query';
import {
  Activity,
  Search,
  PanelLeftClose,
  PanelLeftOpen,
  ChevronRight,
  Bell,
  Building2,
  Calendar,
  CalendarOff,
  Clock,
  CreditCard,
  LogOut,
  Menu,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Users,
  X,
} from 'lucide-react';
import { useEffect, useState, type ReactNode } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { BusinessSelector } from '@/features/businesses/BusinessSelector';
import { getUnreadCount } from '@/services/notificationsApi';
import { useAuthStore } from '@/stores/authStore';
import { Loader } from '@/components/ui/Loader';
import { Modal } from '@/components/ui/Modal';
import { Button } from '@/components/ui/Button';
import { cn } from '@/utils/cn';

interface NavItem {
  label: string;
  to: string;
  icon: typeof Activity;
  requiredPermission?: string;
}

const NAV_ITEMS: NavItem[] = [
  { label: 'Overview', to: '/', icon: Activity },
  {
    label: 'Workforce Overview',
    to: '/workforce',
    icon: Clock,
    requiredPermission: 'attendance.read',
  },
  { label: 'Schedule', to: '/schedule', icon: Calendar },
  { label: 'Attendance', to: '/attendance', icon: Clock },
  { label: 'Leave Management', to: '/leave', icon: CalendarOff },
  { label: 'Availability', to: '/availability', icon: Calendar },
  { label: 'Workforce Settings', to: '/workforce-settings', icon: Sliders },
  {
    label: 'Employees',
    to: '/employees',
    icon: Users,
    requiredPermission: 'employee.read',
  },
  {
    label: 'Compliance',
    to: '/compliance',
    icon: ShieldAlert,
    requiredPermission: 'compliance.read',
  },
  {
    label: 'Reminders',
    to: '/reminders',
    icon: Bell,
    requiredPermission: 'reminder.read',
  },
  {
    label: 'Notifications',
    to: '/notifications',
    icon: Bell,
    requiredPermission: 'notification.read',
  },
  {
    label: 'Billing',
    to: '/billing',
    icon: CreditCard,
    requiredPermission: 'billing.read',
  },
  { label: 'Business settings', to: '/business-settings', icon: Building2 },
  {
    label: 'Team / memberships',
    to: '/team',
    icon: Users,
    requiredPermission: 'membership.read',
  },
  { label: 'Account settings', to: '/account', icon: Settings },
];

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [inboxOpen, setInboxOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [accountOpen, setAccountOpen] = useState(false);
  useEffect(() => {
    function shortcut(event: KeyboardEvent) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setSearchOpen((open) => !open);
      }
    }
    window.addEventListener('keydown', shortcut);
    return () => window.removeEventListener('keydown', shortcut);
  }, []);
  const location = useLocation();
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const activeMembership = useAuthStore((s) => s.getActiveMembership());
  const [loggingOut, setLoggingOut] = useState(false);

  const permissions = new Set(activeMembership?.permissions ?? []);
  const canReadNotifications = permissions.has('notification.read');
  const { data: unreadData } = useQuery({
    queryKey: ['notifications-unread-count', activeMembership?.business_id],
    queryFn: getUnreadCount,
    enabled: canReadNotifications,
    refetchInterval: 30000,
  });
  const visibleNavItems = NAV_ITEMS.filter(
    (item) =>
      !item.requiredPermission || permissions.has(item.requiredPermission)
  );

  const handleLogout = async () => {
    if (loggingOut) return;
    setLoggingOut(true);
    try {
      await logout();
      navigate('/login', { replace: true });
    } finally {
      setLoggingOut(false);
    }
  };

  if (loggingOut) {
    return <Loader label="Signing out…" fullPage />;
  }

  const sections = [
    {
      title: 'Workspace',
      paths: ['/', '/employees', '/compliance', '/reminders'],
    },
    {
      title: 'Workforce',
      paths: [
        '/workforce',
        '/schedule',
        '/attendance',
        '/leave',
        '/availability',
      ],
    },
    {
      title: 'Administration',
      paths: [
        '/notifications',
        '/billing',
        '/business-settings',
        '/workforce-settings',
        '/team',
        '/account',
      ],
    },
  ];
  const active = visibleNavItems.find(
    (item) =>
      location.pathname === item.to ||
      (item.to !== '/' && location.pathname.startsWith(item.to + '/'))
  );
  const pageTitle =
    active?.label ??
    (location.pathname === '/onboarding' ? 'Business setup' : 'Workspace');
  const commands = [...visibleNavItems];
  if (permissions.has('employee.update'))
    commands.push({ to: '/employees/new', label: 'Add employee', icon: Users });
  if (permissions.has('notification.read'))
    commands.push({
      to: '/notification-preferences',
      label: 'Notification preferences',
      icon: Bell,
    });
  function sidebar(compact: boolean, mobile = false) {
    return (
      <div className="flex h-full min-h-0 flex-col">
        <div className="flex h-16 shrink-0 items-center justify-between border-b px-4">
          <Link
            to="/"
            aria-label="Staffora overview"
            onClick={() => setMobileOpen(false)}
            className="flex items-center gap-2 font-semibold tracking-tight"
          >
            <span className="grid size-8 place-items-center rounded-lg bg-primary-600 text-white">
              <ShieldCheck size={19} />
            </span>
            {!compact && 'Staffora'}
          </Link>
          {mobile && (
            <Button
              variant="ghost"
              aria-label="Close navigation menu"
              onClick={() => setMobileOpen(false)}
            >
              <X size={18} />
            </Button>
          )}
        </div>
        <nav
          aria-label="Primary navigation"
          className="flex-1 space-y-4 overflow-y-auto px-2 py-4"
        >
          {sections.map((group) => {
            const items = visibleNavItems.filter((item) =>
              group.paths.includes(item.to)
            );
            return (
              items.length > 0 && (
                <section key={group.title}>
                  <h2
                    className={
                      compact
                        ? 'sr-only'
                        : 'mb-1 px-3 text-xs font-semibold text-muted-foreground'
                    }
                  >
                    {group.title}
                  </h2>
                  {items.map((item) => (
                    <Link
                      key={item.to}
                      to={item.to}
                      title={compact ? item.label : undefined}
                      aria-label={item.label}
                      aria-current={active === item ? 'page' : undefined}
                      onClick={() => setMobileOpen(false)}
                      className={cn(
                        'flex min-h-9 items-center gap-2.5 rounded-md px-3 py-1.5 text-sm',
                        compact && 'justify-center px-1',
                        active === item
                          ? 'bg-primary-50 font-semibold text-primary-700'
                          : 'text-slate-600 hover:bg-slate-100'
                      )}
                    >
                      <item.icon size={18} aria-hidden="true" />
                      {!compact && item.label}
                    </Link>
                  ))}
                </section>
              )
            );
          })}
        </nav>
        <div className="border-t p-2">
          {!compact && (
            <p className="truncate px-3 py-1 text-sm font-semibold">
              {user?.full_name}
            </p>
          )}
          <Button
            variant="ghost"
            aria-label="Sign out"
            title="Sign out"
            pending={loggingOut}
            onClick={() => void handleLogout()}
          >
            <LogOut size={16} />
            {!compact && 'Sign out'}
          </Button>
        </div>
      </div>
    );
  }
  return (
    <div className="min-h-screen bg-canvas text-foreground lg:flex">
      <a
        href="#workspace-content"
        className="sr-only z-50 rounded-md bg-white p-3 focus:not-sr-only focus:fixed"
      >
        Skip to content
      </a>
      <aside
        className={cn(
          'sticky top-0 hidden h-dvh shrink-0 border-r bg-surface lg:block',
          collapsed ? 'w-16' : 'w-[248px]'
        )}
      >
        {sidebar(collapsed)}
      </aside>
      {mobileOpen && (
        <Modal
          drawer
          label="Workspace navigation"
          onClose={() => setMobileOpen(false)}
        >
          {sidebar(false, true)}
        </Modal>
      )}
      <div className="min-w-0 flex-1">
        <header className="flex min-h-16 items-center justify-between gap-2 border-b bg-surface px-3 sm:px-6">
          <div className="flex min-w-0 items-center gap-2">
            <Button
              variant="ghost"
              className="lg:hidden"
              aria-label="Open navigation menu"
              onClick={() => setMobileOpen(true)}
            >
              <Menu size={18} />
            </Button>
            <Button
              variant="ghost"
              className="hidden lg:flex"
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              onClick={() => setCollapsed(!collapsed)}
            >
              {collapsed ? (
                <PanelLeftOpen size={18} />
              ) : (
                <PanelLeftClose size={18} />
              )}
            </Button>
            <BusinessSelector />
          </div>
          <div className="flex shrink-0 items-center gap-1">
            <Button
              variant="ghost"
              aria-label="Search navigation"
              onClick={() => {
                setSearchOpen(true);
              }}
            >
              <Search size={17} />
              <kbd className="hidden rounded border px-1 text-xs md:block">
                Ctrl / ⌘ K
              </kbd>
            </Button>
            {canReadNotifications && (
              <button
                onClick={() => setInboxOpen(true)}
                className="relative rounded-md p-2"
                aria-label={`Open notifications, ${unreadData?.unread_count ?? 0} unread`}
              >
                <Bell size={18} />
                {Boolean(unreadData?.unread_count) && (
                  <span className="absolute right-1 top-1 size-2 rounded-full bg-primary-600" />
                )}
              </button>
            )}
            <button
              aria-label="Open account menu"
              onClick={() => setAccountOpen(true)}
              className="grid size-9 shrink-0 place-items-center rounded-full bg-primary-100 text-xs font-semibold text-primary-700"
            >
              {user?.full_name
                .split(/\s+/)
                .filter(Boolean)
                .map((part) => part[0])
                .slice(0, 2)
                .join('')}
            </button>
          </div>
        </header>
        <main
          id="workspace-content"
          tabIndex={-1}
          className="mx-auto w-full max-w-[1440px] p-4 sm:p-6 xl:p-8"
        >
          <nav
            aria-label="Breadcrumb"
            className="mb-4 flex items-center gap-1.5 text-xs text-muted-foreground"
          >
            <Link to="/">Workspace</Link>
            <ChevronRight size={12} />
            {pageTitle}
            {location.pathname.startsWith('/employees/') &&
              (location.pathname === '/employees/new'
                ? ' / Add employee'
                : ' / Profile')}
          </nav>
          {children}
        </main>
      </div>
      {accountOpen && (
        <Modal label="Account menu" onClose={() => setAccountOpen(false)}>
          <div className="space-y-3 p-5">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold">{user?.full_name}</h2>
              <Button
                variant="ghost"
                aria-label="Close account menu"
                onClick={() => setAccountOpen(false)}
              >
                <X size={16} />
              </Button>
            </div>
            <p className="text-sm">{activeMembership?.role_name}</p>
            <Link
              to="/account"
              onClick={() => setAccountOpen(false)}
              className="block text-sm text-primary-700"
            >
              Account settings
            </Link>
            <Button variant="outline" pending={loggingOut} onClick={() => void handleLogout()}>
              Sign out
            </Button>
          </div>
        </Modal>
      )}
      {inboxOpen && canReadNotifications && (
        <NotificationPanel onClose={() => setInboxOpen(false)} />
      )}
      {searchOpen && (
        <Modal label="Search navigation" onClose={() => setSearchOpen(false)}>
          <Command label="Workspace pages and actions" loop>
            <div className="flex items-center gap-2 border-b p-3">
              <Search size={18} />
              <Command.Input
                autoFocus
                aria-label="Find a page"
                placeholder="Find a page or action…"
                className="min-w-0 flex-1 px-2"
              />
              <Button
                variant="ghost"
                aria-label="Close search"
                onClick={() => setSearchOpen(false)}
              >
                <X size={16} />
              </Button>
            </div>
            <Command.List className="max-h-[50vh] overflow-y-auto p-2">
              <Command.Empty className="p-3 text-sm">
                No matching pages.
              </Command.Empty>
              {commands.map((item) => (
                <Command.Item
                  key={item.to}
                  value={item.label}
                  onSelect={() => {
                    navigate(item.to);
                    setSearchOpen(false);
                  }}
                  className="flex cursor-pointer items-center gap-3 rounded-md p-2.5 text-sm data-[selected=true]:bg-primary-50 data-[selected=true]:text-primary-700"
                >
                  <item.icon size={16} />
                  {item.label}
                </Command.Item>
              ))}
            </Command.List>
          </Command>
        </Modal>
      )}
    </div>
  );
}
