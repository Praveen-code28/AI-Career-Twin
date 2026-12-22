/**
 * Privacy & Data Settings Page
 */

import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { StatusBadge } from '../../../components/common/Badge';
import { useAuth } from '../../../hooks/useAuth';
import { useToast } from '../../../components/feedback/Toaster';
import { api } from '../../../services/api/client';

export function PrivacyDataSettingsPage() {
  const { logout } = useAuth();
  const { success: toastSuccess, error: toastError } = useToast();

  const handleDeleteAccount = async () => {
    if (confirm('Are you sure you want to delete your account? This action cannot be undone.')) {
      try {
        await api.profile.deleteAccount();
        logout();
        toastSuccess('Account deleted', 'Your account and all data have been permanently removed.');
        window.location.href = '/';
      } catch {
        toastError('Failed to delete', 'Please try again.');
      }
    }
  };

  return (
    <div className="w-full max-w-3xl mx-auto">
      <div className="mb-gutter-xl">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Privacy & Data</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Control your data and privacy settings</p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader title="Cloud Processing Consent" subtitle="Control how your personal data is processed" />
        <CardContent>
          <div className="space-y-gutter-lg">
            <div className="p-gutter-base rounded-lg bg-light-surface-container-low border border-light-outline-variant">
              <div className="flex items-start justify-between gap-gutter-md">
                <div>
                  <h3 className="font-title text-title-sm text-light-on-surface">Allow Cloud AI Processing</h3>
                  <p className="font-body text-body-sm text-light-on-surface-variant mt-gutter-xs">
                    When enabled, CareerTwin AI may use Adaption cloud models for enhanced analysis of your resume, interviews, and career data.
                    Personal identifiers are redacted before sending to the cloud.
                  </p>
                </div>
                <label className="relative inline-flex items-center cursor-pointer shrink-0">
                  <input type="checkbox" className="sr-only peer" defaultChecked={false} />
                  <div className="w-11 h-6 bg-light-surface-container-highest peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-light-primary rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-light-outline-variant after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-light-primary"></div>
                </label>
              </div>
            </div>

            <div className="p-gutter-base rounded-lg bg-light-surface-container-low border border-light-outline-variant">
              <h3 className="font-title text-title-sm text-light-on-surface mb-gutter-sm">Data Retention</h3>
              <div className="space-y-gutter-sm text-body-sm text-light-on-surface-variant">
                <p>• Resume files are stored for 30 days after analysis, then automatically deleted.</p>
                <p>• Analysis results and career twin data are retained until you delete them.</p>
                <p>• Interview transcripts are kept until you delete the session.</p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card variant="elevated" padding="lg" className="mt-gutter-lg">
        <CardHeader title="Data Management" subtitle="Export or delete your data" />
        <CardContent>
          <div className="flex flex-col sm:flex-row gap-gutter-md">
            <Button variant="secondary">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">download</span>
              Export My Data
            </Button>
            <Button variant="outline" type="button" onClick={handleDeleteAccount}>
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">delete_forever</span>
              Delete Account
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card variant="elevated" padding="lg" className="mt-gutter-lg">
        <CardHeader title="Privacy Information" subtitle="How we handle your data" />
        <CardContent>
          <div className="space-y-gutter-md text-body-sm text-light-on-surface-variant">
            <p><strong>Local-first processing:</strong> By default, all AI processing happens locally on our servers using Ollama models. Your data never leaves our infrastructure unless you explicitly consent to cloud processing.</p>
            <p><strong>Cloud processing:</strong> When you enable cloud processing, we use Adaption's API for enhanced analysis. Before sending any data, we redact emails, phone numbers, LinkedIn URLs, and other direct identifiers.</p>
            <p><strong>Data ownership:</strong> You own all your data. You can export or delete it at any time.</p>
            <p><strong>No training on your data:</strong> We never use your personal data to train or improve our models.</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}