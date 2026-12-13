/**
 * Project Audit Page - Placeholder
 */

import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { StatusBadge } from '../../../components/common/Badge';

export function ProjectAuditPage() {
  return (
    <div className="w-full max-w-4xl mx-auto">
      <div className="mb-gutter-xl">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Project Audit</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Audit GitHub repositories and score your portfolio</p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Portfolio Audit"
          subtitle="Enter GitHub repositories to audit code quality, testing, documentation, and more"
          badge={<StatusBadge label="Cloud Preferred" variant="ai-generated" />}
        />
        <CardContent>
          <form className="space-y-gutter-lg">
            <div>
              <label className="block text-label-md text-light-on-surface mb-gutter-sm">GitHub Repositories</label>
              <div className="space-y-gutter-sm">
                <Input placeholder="owner/repo or https://github.com/owner/repo" />
                <Input placeholder="owner/repo or https://github.com/owner/repo" />
                <Input placeholder="owner/repo or https://github.com/owner/repo (max 8)" />
              </div>
              <p className="font-body text-body-sm text-light-outline mt-gutter-xs">Up to 8 repositories. Enter as owner/repo or full GitHub URL.</p>
            </div>

            <Input label="Target Role (optional)" placeholder="e.g., Senior Backend Engineer" />

            <Button variant="with-icon" type="submit">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">code_blocks</span>
              Audit Projects
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}