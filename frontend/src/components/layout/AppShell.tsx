/**
 * App Shell Component
 * Main layout wrapper with sidebar, header, and content area
 */

import { Outlet, useLocation } from 'react-router-dom';
import { useState, useEffect } from 'react';
import { clsx } from 'clsx';
import { Sidebar } from './Sidebar';
import { Header } from './Header';
import { useAuth } from '../../hooks/useAuth';

interface AppShellProps {
  children?: React.ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  const location = useLocation();
  const { user } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [isMobile, setIsMobile] = useState(false);

  useEffect(() => {
    const checkMobile = () => setIsMobile(window.innerWidth < 1024);
    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  // Close mobile sidebar on route change
  useEffect(() => {
    if (isMobile) {
      setSidebarOpen(false);
    }
  }, [location.pathname, isMobile]);

  const handleMenuClick = () => setSidebarOpen(true);
  const handleSidebarClose = () => setSidebarOpen(false);
  const handleToggleCollapse = () => setSidebarCollapsed(!sidebarCollapsed);

  const userInitials = user?.full_name
    ? user.full_name
        .split(' ')
        .map((n) => n[0])
        .join('')
        .toUpperCase()
        .slice(0, 2)
    : 'U';

  const userRole = user ? 'Career Twin User' : undefined;

  return (
    <div className="min-h-screen bg-light-background flex flex-col lg:flex-row">
      <Sidebar
        isOpen={sidebarOpen}
        onClose={handleSidebarClose}
        collapsed={sidebarCollapsed}
        onToggleCollapse={handleToggleCollapse}
        user={user ? { name: user.full_name || 'User', initials: userInitials, role: userRole } : undefined}
      />

      <div className={clsx('flex-1 flex flex-col min-w-0', sidebarCollapsed ? 'lg:pl-16' : 'lg:pl-64')}>
        <Header
          onMenuClick={handleMenuClick}
          pageTitle={children ? undefined : undefined}
        />

        <main className="flex-1 w-full max-w-7xl mx-auto p-gutter-base lg:p-gutter-lg flex flex-col gap-gutter-lg">
          {children || <Outlet />}
        </main>
      </div>
    </div>
  );
}

// ============================================
// Public Layout (for auth pages, landing, etc.)
// ============================================

interface PublicLayoutProps {
  children: React.ReactNode;
  showHeader?: boolean;
  showFooter?: boolean;
}

export function PublicLayout({ children, showHeader = true, showFooter = true }: PublicLayoutProps) {
  return (
    <div className="min-h-screen bg-light-background flex flex-col">
      {showHeader && (
        <header className="bg-light-surface border-b border-light-outline-variant sticky top-0 z-20">
          <div className="max-w-7xl mx-auto h-16 px-gutter-base lg:px-gutter-lg flex items-center justify-between gap-gutter-base">
            <a href="/" className="flex items-center gap-gutter-sm">
              <div className="w-7 h-7 rounded bg-light-primary text-light-on-primary flex items-center justify-center shrink-0">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                  <rect x="2" y="2" width="5" height="12" rx="1.5" stroke="currentColor" strokeWidth="1.5" />
                  <rect x="9" y="2" width="5" height="12" rx="1.5" stroke="currentColor" strokeWidth="1.5" strokeOpacity="0.6" />
                </svg>
              </div>
              <span className="font-title text-title-md text-light-on-surface">CareerTwin AI</span>
            </a>

            <nav aria-label="Primary" className="hidden md:flex items-center gap-gutter-lg">
              <a href="#product" className="font-label text-label-lg text-light-on-surface-variant hover:text-light-on-surface">Product</a>
              <a href="#features" className="font-label text-label-lg text-light-on-surface-variant hover:text-light-on-surface">Features</a>
              <a href="#how-it-works" className="font-label text-label-lg text-light-on-surface-variant hover:text-light-on-surface">How it works</a>
              <a href="#faq" className="font-label text-label-lg text-light-on-surface-variant hover:text-light-on-surface">FAQ</a>
            </nav>

            <div className="flex items-center gap-gutter-sm">
              <a href="/sign-in" className="font-label text-label-lg text-light-on-surface-variant hover:text-light-on-surface px-gutter-md py-gutter-sm">Sign in</a>
              <a href="/sign-up" className="inline-flex items-center justify-center px-gutter-base py-gutter-sm rounded bg-light-primary text-light-on-primary hover:opacity-95 whitespace-nowrap font-label text-label-lg">
                Get started
              </a>
            </div>
          </div>
        </header>
      )}

      <main className="flex-1 w-full max-w-7xl mx-auto px-gutter-base lg:px-gutter-lg py-gutter-xl">
        {children}
      </main>

      {showFooter && (
        <footer className="bg-light-surface border-t border-light-outline-variant py-gutter-lg">
          <div className="max-w-7xl mx-auto px-gutter-base lg:px-gutter-lg flex flex-wrap items-center justify-between gap-gutter-base text-light-outline">
            <span className="font-title text-title-sm text-light-on-surface">CareerTwin AI</span>
            <div className="flex items-center gap-gutter-lg font-label text-label-md">
              <a href="/sign-in" className="hover:text-light-on-surface">Sign in</a>
              <a href="/sign-up" className="hover:text-light-on-surface">Create account</a>
              <a href="/settings/privacy" className="hover:text-light-on-surface">Privacy &amp; Data</a>
            </div>
          </div>
        </footer>
      )}
    </div>
  );
}

// ============================================
// Empty Layout (for full-screen pages)
// ============================================

export function EmptyLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-light-background">
      {children}
    </div>
  );
}