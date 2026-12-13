/**
 * Top Header Component
 * Based on the CareerTwin AI design system
 */

import { useState, useRef, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { clsx } from 'clsx';
import { Badge } from '../common/Badge';
import { useAuth } from '../../hooks/useAuth';

interface HeaderProps {
  onMenuClick: () => void;
  breadcrumbs?: Array<{ label: string; path?: string }>;
  pageTitle?: string;
  actions?: React.ReactNode;
}

export function Header({ onMenuClick, breadcrumbs, pageTitle, actions }: HeaderProps) {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuth();
  const [showProfileMenu, setShowProfileMenu] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);
  const profileMenuRef = useRef<HTMLDivElement>(null);
  const notificationsRef = useRef<HTMLDivElement>(null);

  // Close dropdowns when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (profileMenuRef.current && !profileMenuRef.current.contains(event.target as Node)) {
        setShowProfileMenu(false);
      }
      if (notificationsRef.current && !notificationsRef.current.contains(event.target as Node)) {
        setShowNotifications(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleLogout = () => {
    logout();
    navigate('/sign-in');
  };

  const getInitials = (name?: string) => {
    if (!name) return 'U';
    return name
      .split(' ')
      .map((n) => n[0])
      .join('')
      .toUpperCase()
      .slice(0, 2);
  };

  // Build breadcrumbs from location if not provided
  const computedBreadcrumbs = breadcrumbs || (() => {
    const segments = location.pathname.split('/').filter(Boolean);
    return segments.map((segment, index) => {
      const path = '/' + segments.slice(0, index + 1).join('/');
      const label = segment
        .split('-')
        .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');
      return { label, path };
    });
  })();

  return (
    <header className="h-14 bg-light-surface border-b border-light-outline-variant px-gutter-base lg:px-gutter-lg flex items-center justify-between gap-gutter-base sticky top-0 z-20">
      <div className="flex items-center gap-gutter-md min-w-0">
        <button
          id="mobile-menu-btn"
          type="button"
          onClick={onMenuClick}
          aria-label="Open navigation"
          className="lg:hidden inline-flex items-center justify-center w-9 h-9 rounded border border-light-outline-variant text-light-on-surface hover:bg-light-surface-container-low"
        >
          <span className="material-symbols-outlined text-[20px]" aria-hidden="true">menu</span>
        </button>
        <nav aria-label="Breadcrumb" className="flex items-center gap-gutter-sm min-w-0">
          <span className="font-body text-body-sm text-light-outline hidden sm:inline">CareerTwin AI</span>
          <span className="text-light-outline hidden sm:inline" aria-hidden="true">/</span>
          {computedBreadcrumbs.map((crumb, index) => (
            <span key={crumb.path} className="flex items-center gap-gutter-sm">
              {index > 0 && <span className="text-light-outline" aria-hidden="true">/</span>}
              {crumb.path && index < computedBreadcrumbs.length - 1 ? (
                <a href={crumb.path} className="font-body text-body-sm text-light-outline hover:text-light-on-surface">
                  {crumb.label}
                </a>
              ) : (
                <span className="font-title text-title-sm text-light-on-surface truncate">{crumb.label}</span>
              )}
            </span>
          ))}
          {pageTitle && computedBreadcrumbs.length === 0 && (
            <span className="font-title text-title-sm text-light-on-surface truncate">{pageTitle}</span>
          )}
        </nav>
      </div>

      <div className="flex items-center gap-gutter-md">
        {/* Global Search */}
        <div className="relative hidden md:flex items-center">
          <span aria-hidden="true" className="material-symbols-outlined text-[18px] text-light-outline absolute left-gutter-md pointer-events-none">search</span>
          <input
            id="global-search"
            type="search"
            placeholder="Search skills, roles, reports..."
            aria-label="Global search"
            className="w-64 lg:w-80 rounded border border-light-outline-variant bg-light-surface-container-low pl-9 pr-12 py-gutter-xs text-body-sm text-light-on-surface placeholder:text-light-outline focus:bg-light-surface focus:border-light-primary focus:ring-1 focus:ring-light-primary focus:outline-none"
          />
          <kbd className="absolute right-gutter-sm px-gutter-xs py-gutter-xs rounded-xs bg-light-surface border border-light-outline-variant font-mono text-mono-sm text-light-outline pointer-events-none">⌘K</kbd>
        </div>

        {/* Notifications */}
        <div className="relative">
          <button
            type="button"
            aria-label="Notifications"
            onClick={() => setShowNotifications(!showNotifications)}
            className={clsx(
              'relative inline-flex items-center justify-center w-9 h-9 rounded border transition-colors duration-state-change',
              showNotifications
                ? 'bg-light-surface-container-low border-light-primary text-light-primary'
                : 'bg-light-surface border-light-outline-variant text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface'
            )}
          >
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">notifications</span>
            <Badge variant="dot" dotColor="primary" className="absolute top-1.5 right-1.5" />
          </button>
          {showNotifications && (
            <div
              ref={notificationsRef}
              className="absolute right-0 top-full mt-gutter-sm w-80 bg-light-surface border border-light-outline-variant rounded-lg shadow-lg py-gutter-sm z-50"
              role="menu"
            >
              <div className="px-gutter-base py-gutter-sm border-b border-light-outline-variant">
                <h3 className="font-title text-title-sm text-light-on-surface">Notifications</h3>
              </div>
              <div className="max-h-96 overflow-y-auto">
                <div className="p-gutter-base text-center text-light-on-surface-variant">
                  <span className="material-symbols-outlined text-[32px] block mb-gutter-sm">notifications_none</span>
                  <p className="font-body text-body-sm">No notifications yet</p>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Profile Menu */}
        <div className="relative" ref={profileMenuRef}>
          <button
            type="button"
            aria-label="Account menu"
            aria-expanded={showProfileMenu}
            aria-haspopup="true"
            onClick={() => setShowProfileMenu(!showProfileMenu)}
            className={clsx(
              'inline-flex items-center gap-gutter-sm pl-gutter-xs pr-gutter-sm py-gutter-xs rounded border transition-colors duration-state-change',
              showProfileMenu
                ? 'bg-light-surface-container-low border-light-primary'
                : 'bg-light-surface border-light-outline-variant hover:bg-light-surface-container-low'
            )}
          >
            <span className="w-6 h-6 rounded-full bg-light-primary-container text-light-on-primary-container flex items-center justify-center font-label text-label-md">
              {user ? getInitials(user.full_name) : 'U'}
            </span>
            <span className="font-label text-label-md text-light-on-surface hidden sm:inline">
              {user?.full_name || 'Account'}
            </span>
            <span className={clsx('material-symbols-outlined text-[16px] text-light-outline transition-transform duration-state-change', showProfileMenu && 'rotate-180')} aria-hidden="true">expand_more</span>
          </button>

          {showProfileMenu && (
            <div
              className="absolute right-0 top-full mt-gutter-sm w-56 bg-light-surface border border-light-outline-variant rounded-lg shadow-lg py-gutter-sm z-50"
              role="menu"
            >
              <div className="px-gutter-base py-gutter-sm border-b border-light-outline-variant">
                <p className="font-title text-title-sm text-light-on-surface">{user?.full_name || 'User'}</p>
                <p className="font-body text-body-sm text-light-outline truncate">{user?.email}</p>
              </div>
              <nav className="p-gutter-sm" aria-label="Account menu">
                <a href="/settings" className="flex items-center gap-gutter-md px-gutter-md py-gutter-sm rounded text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface" role="menuitem">
                  <span className="material-symbols-outlined text-[18px]" aria-hidden="true">settings</span>
                  <span className="font-label text-label-md">Settings</span>
                </a>
                <a href="/settings/profile" className="flex items-center gap-gutter-md px-gutter-md py-gutter-sm rounded text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface" role="menuitem">
                  <span className="material-symbols-outlined text-[18px]" aria-hidden="true">person</span>
                  <span className="font-label text-label-md">Profile</span>
                </a>
                <a href="/settings/privacy" className="flex items-center gap-gutter-md px-gutter-md py-gutter-sm rounded text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface" role="menuitem">
                  <span className="material-symbols-outlined text-[18px]" aria-hidden="true">privacy_tip</span>
                  <span className="font-label text-label-md">Privacy & Data</span>
                </a>
              </nav>
              <div className="border-t border-light-outline-variant p-gutter-sm">
                <button
                  onClick={handleLogout}
                  className="w-full flex items-center gap-gutter-md px-gutter-md py-gutter-sm rounded text-light-error hover:bg-light-error-container hover:text-light-on-error"
                  role="menuitem"
                >
                  <span className="material-symbols-outlined text-[18px]" aria-hidden="true">logout</span>
                  <span className="font-label text-label-md">Sign out</span>
                </button>
              </div>
            </div>
          )}
        </div>

        {actions}
      </div>
    </header>
  );
}