/**
 * General Settings Page - Placeholder
 */

import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { StatusBadge } from '../../../components/common/Badge';
import { useAuth } from '../../../hooks/useAuth';
import { useToast } from '../../../components/feedback/Toaster';

export function GeneralSettingsPage() {
  const { user } = useAuth();
  const { toast } = useToast();

  return (
    <div className="w-full max-w-3xl mx-auto">
      <div className="mb-gutter-xl">
        <h1 className="font-headline text-headline-lg text-light-on-surface">General Settings</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Application preferences and appearance</p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader title="Appearance" subtitle="Customize how CareerTwin AI looks" />
        <CardContent>
          <div className="space-y-gutter-lg">
            <div>
              <label className="block text-label-md text-light-on-surface mb-gutter-sm">Theme</label>
              <div className="flex gap-gutter-md">
                <button type="button" className="flex flex-col items-center gap-gutter-sm px-gutter-lg py-gutter-md rounded-lg border-2 border-light-primary bg-light-primary-container text-light-on-primary-container transition-colors">
                  <span className="material-symbols-outlined text-[24px]">light_mode</span>
                  <span className="font-label text-label-md">Light</span>
                  <StatusBadge label="Active" variant="verified" size="sm" />
                </button>
                <button type="button" className="flex flex-col items-center gap-gutter-sm px-gutter-lg py-gutter-md rounded-lg border border-light-outline-variant hover:border-light-primary hover:bg-light-surface-container-low transition-colors">
                  <span className="material-symbols-outlined text-[24px]">dark_mode</span>
                  <span className="font-label text-label-md">Dark</span>
                  <span className="font-label text-label-sm text-light-outline">Coming soon</span>
                </button>
                <button type="button" className="flex flex-col items-center gap-gutter-sm px-gutter-lg py-gutter-md rounded-lg border border-light-outline-variant hover:border-light-primary hover:bg-light-surface-container-low transition-colors">
                  <span className="material-symbols-outlined text-[24px]">settings_brightness</span>
                  <span className="font-label text-label-md">System</span>
                  <span className="font-label text-label-sm text-light-outline">Coming soon</span>
                </button>
              </div>
            </div>

            <div>
              <label className="block text-label-md text-light-on-surface mb-gutter-sm">Density</label>
              <div className="flex gap-gutter-md">
                <button type="button" className="flex flex-col items-center gap-gutter-sm px-gutter-lg py-gutter-md rounded-lg border border-light-outline-variant hover:border-light-primary hover:bg-light-surface-container-low transition-colors">
                  <span className="material-symbols-outlined text-[24px]">comfortable</span>
                  <span className="font-label text-label-md">Comfortable</span>
                </button>
                <button type="button" className="flex flex-col items-center gap-gutter-sm px-gutter-lg py-gutter-md rounded-lg border-2 border-light-primary bg-light-primary-container text-light-on-primary-container transition-colors">
                  <span className="material-symbols-outlined text-[24px]">cozy</span>
                  <span className="font-label text-label-md">Compact</span>
                </button>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card variant="elevated" padding="lg" className="mt-gutter-lg">
        <CardHeader title="Notifications" subtitle="Configure notification preferences" />
        <CardContent>
          <div className="space-y-gutter-md">
            <label className="flex items-center justify-between">
              <div>
                <p className="font-title text-title-sm text-light-on-surface">Email notifications</p>
                <p className="font-body text-body-sm text-light-on-surface-variant">Receive updates about your career progress</p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input type="checkbox" className="sr-only peer" defaultChecked={true} />
                <div className="w-11 h-6 bg-light-primary peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-light-primary rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-light-outline-variant after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-light-primary"></div>
              </label>
            </label>

            <label className="flex items-center justify-between">
              <div>
                <p className="font-title text-title-sm text-light-on-surface">Interview reminders</p>
                <p className="font-body text-body-sm text-light-on-surface-variant">Get reminded before scheduled interviews</p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input type="checkbox" className="sr-only peer" defaultChecked={true} />
                <div className="w-11 h-6 bg-light-primary peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-light-primary rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-light-outline-variant after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-light-primary"></div>
              </label>
            </label>

            <label className="flex items-center justify-between">
              <div>
                <p className="font-title text-title-sm text-light-on-surface">Weekly progress summary</p>
                <p className="font-body text-body-sm text-light-on-surface-variant">Receive a weekly summary of your career development</p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input type="checkbox" className="sr-only peer" defaultChecked={false} />
                <div className="w-11 h-6 bg-light-surface-container-highest peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-light-primary rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-light-outline-variant after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-light-primary"></div>
              </label>
            </label>
          </div>
        </CardContent>
      </Card>

      <Card variant="elevated" padding="lg" className="mt-gutter-lg">
        <CardHeader title="Danger Zone" subtitle="Irreversible actions" />
        <CardContent>
          <div className="p-gutter-base rounded-lg bg-light-error-container border border-light-error">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-title text-title-sm text-light-on-error">Delete all data</h3>
                <p className="font-body text-body-sm text-light-on-error/80 mt-gutter-xs">
                  Permanently delete your account, all career data, interviews, reports, and checkpoints. This cannot be undone.
                </p>
              </div>
              <Button variant="outline" type="button" className="text-light-error border-light-error hover:bg-light-error hover:text-light-on-error">
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">delete_forever</span>
                Delete Account
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}