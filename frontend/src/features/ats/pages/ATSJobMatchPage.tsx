/**
 * ATS Job Match Page - Placeholder
 */

import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { StatusBadge } from '../../../components/common/Badge';

export function ATSJobMatchPage() {
  return (
    <div className="w-full max-w-4xl mx-auto">
      <div className="mb-gutter-xl">
        <h1 className="font-headline text-headline-lg text-light-on-surface">ATS Job Match</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Analyze your resume against a job description</p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="ATS Analysis"
          subtitle="Compare your resume with a job description to see keyword alignment and gaps"
          badge={<StatusBadge label="Heuristic Score" variant="warning" />}
        />
        <CardContent>
          <form className="space-y-gutter-lg">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <Input label="Job Title" placeholder="e.g., Senior ML Engineer" />
              <Input label="Company" placeholder="e.g., TechCorp" />
            </div>

            <div>
              <label className="block text-label-md text-light-on-surface mb-gutter-sm">Job Description</label>
              <textarea
                rows={10}
                className="w-full rounded border border-light-outline-variant bg-light-surface text-light-on-surface placeholder:text-light-outline px-gutter-md py-gutter-sm focus:outline-none focus:ring-1 focus:ring-light-primary focus:border-light-primary transition-state"
                placeholder="Paste the full job description here..."
              />
            </div>

            <div className="flex flex-col sm:flex-row gap-gutter-md pt-gutter-lg border-t border-light-outline-variant">
              <Button variant="with-icon" type="submit">
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">troubleshoot</span>
                Run ATS Analysis
              </Button>
              <Button variant="secondary" type="button">Clear</Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}