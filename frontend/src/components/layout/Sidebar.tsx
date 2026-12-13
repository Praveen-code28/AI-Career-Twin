/**
 * Sidebar Navigation Component
 * Based on the CareerTwin AI design system
 */

import { NavLink, useLocation } from 'react-router-dom';
import { clsx } from 'clsx';
import { useState, useEffect } from 'react';

interface NavItem {
  path: string;
  label: string;
  icon: string;
  badge?: string;
  badgeVariant?: 'default' | 'primary' | 'secondary' | 'success' | 'warning' | 'error' | 'neutral';
}

const navigationItems: NavItem[] = [
  { path: '/dashboard', label: 'Overview', icon: 'dashboard' },
  { path: '/career-twin', label: 'My Career Twin', icon: 'badge' },
  { path: '/resume-intelligence', label: 'Resume Intelligence', icon: 'description' },
  { path: '/future-skills', label: 'Future Skills', icon: 'trending_up' },
  { path: '/company-match', label: 'Company Match', icon: 'apartment' },
  { path: '/project-audit', label: 'Project Audit', icon: 'code_blocks' },
  { path: '/interviews', label: 'Interview Studio', icon: 'mic' },
  { path: '/roadmap', label: 'Career Roadmap', icon: 'route' },
  { path: '/reports', label: 'Reports', icon: 'summarize' },
];

const bottomItems: NavItem[] = [
  { path: '/settings', label: 'Settings', icon: 'settings' },
  { path: '/help', label: 'Help and support', icon: 'help' },
];

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
  collapsed?: boolean;
  onToggleCollapse?: () => void;
  user?: {
    name: string;
    initials: string;
    role?: string;
  };
}

export function Sidebar({ isOpen, onClose, collapsed = false, onToggleCollapse, user }: SidebarProps) {
  const location = useLocation();
  const [isMobile, setIsMobile] = useState(false);

  useEffect(() => {
    const checkMobile = () => setIsMobile(window.innerWidth < 1024);
    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  const handleNavClick = () => {
    if (isMobile) onClose();
  };

  if (collapsed) {
    return (
      <aside
        className={clsx(
          'fixed inset-y-0 left-0 z-40 w-16 bg-light-surface border-r border-light-outline-variant flex flex-col justify-between transition-transform duration-surface-enter ease-surface-enter',
          isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
        aria-label="Primary navigation (collapsed)"
      >
        <div className="flex flex-col">
          <div className="h-14 px-gutter-sm border-b border-light-outline-variant flex items-center justify-center">
            <button
              type="button"
              onClick={onToggleCollapse}
              aria-label="Expand sidebar"
              className="inline-flex items-center justify-center w-7 h-7 rounded text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface transition-colors duration-state-change"
            >
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">dock_to_left</span>
            </button>
          </div>
          <nav className="p-gutter-md flex flex-col gap-gutter-xs" aria-label="Main sections">
            {navigationItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={handleNavClick}
                className={({ isActive }) =>
                  clsx(
                    'flex items-center justify-center gap-gutter-md px-gutter-md py-gutter-sm rounded transition-colors duration-state-change',
                    isActive
                      ? 'bg-light-primary-container text-light-on-primary-container'
                      : 'text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface'
                  )
                }
                title={item.label}
                aria-label={item.label}
              >
                <span className="material-symbols-outlined text-[18px] shrink-0" aria-hidden="true">{item.icon}</span>
              </NavLink>
            ))}
          </nav>
        </div>
        <div className="p-gutter-md border-t border-light-outline-variant flex flex-col gap-gutter-xs">
          {bottomItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={handleNavClick}
              className={({ isActive }) =>
                clsx(
                  'flex items-center justify-center gap-gutter-md px-gutter-md py-gutter-sm rounded transition-colors duration-state-change',
                  isActive
                    ? 'bg-light-primary-container text-light-on-primary-container'
                    : 'text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface'
                )
              }
              title={item.label}
              aria-label={item.label}
            >
              <span className="material-symbols-outlined text-[18px] shrink-0" aria-hidden="true">{item.icon}</span>
            </NavLink>
          ))}
        </div>
      </aside>
    );
  }

  return (
    <>
      {isMobile && isOpen && (
        <div
          id="mobile-backdrop"
          className="fixed inset-0 bg-light-scrim/40 z-30 lg:hidden"
          aria-hidden="true"
          onClick={onClose}
        />
      )}
      <aside
        id="app-sidebar"
        className={clsx(
          'fixed inset-y-0 left-0 z-40 w-64 bg-light-surface border-r border-light-outline-variant flex flex-col justify-between min-h-screen transform transition-transform duration-surface-enter ease-surface-enter lg:static lg:translate-x-0 lg:shrink-0',
          isMobile ? (isOpen ? 'translate-x-0' : '-translate-x-full') : 'translate-x-0'
        )}
        aria-label="Primary navigation"
      >
        <div className="flex flex-col">
          <div className="h-14 px-gutter-base border-b border-light-outline-variant flex items-center justify-between gap-gutter-sm">
            <NavLink to="/dashboard" className="flex items-center gap-gutter-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary rounded">
              <div className="w-7 h-7 rounded bg-light-primary text-light-on-primary flex items-center justify-center shrink-0">
                <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                  <rect x="2" y="2" width="5" height="12" rx="1.5" stroke="currentColor" strokeWidth="1.5" />
                  <rect x="9" y="2" width="5" height="12" rx="1.5" stroke="currentColor" strokeWidth="1.5" strokeOpacity="0.6" />
                </svg>
              </div>
              <span className="sidebar-label font-title text-title-md text-light-on-surface whitespace-nowrap">CareerTwin AI</span>
            </NavLink>
            <div className="flex items-center gap-gutter-xs">
              {onToggleCollapse && (
                <button
                  type="button"
                  onClick={onToggleCollapse}
                  aria-label="Collapse sidebar"
                  className="hidden lg:inline-flex items-center justify-center w-7 h-7 rounded text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface transition-colors duration-state-change"
                >
                  <span className="material-symbols-outlined text-[18px]" aria-hidden="true">dock_to_right</span>
                </button>
              )}
              {isMobile && (
                <button
                  type="button"
                  onClick={onClose}
                  aria-label="Close navigation"
                  className="lg:hidden inline-flex items-center justify-center w-7 h-7 rounded text-light-on-surface-variant hover:bg-light-surface-container-low"
                >
                  <span className="material-symbols-outlined text-[18px]" aria-hidden="true">close</span>
                </button>
              )}
            </div>
          </div>

          <nav className="p-gutter-md flex flex-col gap-gutter-xs" aria-label="Main sections">
            {navigationItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={handleNavClick}
                className={({ isActive }) =>
                  clsx(
                    'flex items-center gap-gutter-md px-gutter-md py-gutter-sm rounded transition-colors duration-state-change',
                    isActive
                      ? 'bg-light-primary-container text-light-on-primary-container'
                      : 'text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface'
                  )
                }
              >
                <span className="material-symbols-outlined text-[18px] shrink-0" aria-hidden="true">{item.icon}</span>
                <span className="sidebar-label font-label text-label-lg whitespace-nowrap">{item.label}</span>
                {item.badge && (
                  <span className="inline-flex items-center px-gutter-sm py-gutter-xs rounded-sm bg-light-primary-container text-light-on-primary-container font-mono text-mono-sm tabular-nums ml-auto">
                    {item.badge}
                  </span>
                )}
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="p-gutter-md border-t border-light-outline-variant flex flex-col gap-gutter-xs">
          {bottomItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={handleNavClick}
              className={({ isActive }) =>
                clsx(
                  'flex items-center gap-gutter-md px-gutter-md py-gutter-sm rounded transition-colors duration-state-change',
                  isActive
                    ? 'bg-light-primary-container text-light-on-primary-container'
                    : 'text-light-on-surface-variant hover:bg-light-surface-container-low hover:text-light-on-surface'
                )
              }
            >
              <span className="material-symbols-outlined text-[18px] shrink-0" aria-hidden="true">{item.icon}</span>
              <span className="sidebar-label font-label text-label-lg whitespace-nowrap">{item.label}</span>
            </NavLink>
          ))}

          {user && (
            <div className="mt-gutter-sm pt-gutter-sm border-t border-light-outline-variant flex items-center gap-gutter-md px-gutter-sm py-gutter-xs">
              <div className="w-8 h-8 rounded-full bg-light-primary-container text-light-on-primary-container flex items-center justify-center shrink-0">
                <span className="font-label text-label-md">{user.initials}</span>
              </div>
              <div className="sidebar-label flex flex-col min-w-0">
                <span className="font-title text-title-sm text-light-on-surface truncate">{user.name}</span>
                {user.role && <span className="font-label text-label-md text-light-outline truncate">{user.role}</span>}
              </div>
            </div>
          )}
        </div>
      </aside>
    </>
  );
}