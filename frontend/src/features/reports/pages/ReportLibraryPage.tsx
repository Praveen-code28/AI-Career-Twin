/**
 * Report Library Page - Placeholder
 */

import { Link } from 'react-router-dom';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Badge } from '../../../components/common/Badge';

export function ReportLibraryPage() {
  return (
    <div className="w-full max-w-4xl mx-auto">
      <div className="mb-gutter-xl flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Report Library</h1>
        <Button variant="with-icon">
          <span className="material-symbols-outlined text-[18px]" aria-hidden="true">add</span>
          Generate Report
        </Button>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader title="Reports" subtitle="Your generated career readiness reports" />
        <CardContent>
          <div className="text-center py-gutter-xl">
            <div className="w-24 h-24 mx-auto mb-gutter-lg rounded-full bg-light-primary-container flex items-center justify-center">
              <span className="material-symbols-outlined text-[48px] text-light-primary">summarize</span>
            </div>
            <h3 className="font-headline text-headline-md text-light-on-surface">No Reports Yet</h3>
            <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm max-w-md mx-auto">
              Generate your first career readiness report to see an executive summary of your progress.
            </p>
            <Button variant="with-icon" size="lg" className="mt-gutter-lg">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">add</span>
              Generate Report
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}