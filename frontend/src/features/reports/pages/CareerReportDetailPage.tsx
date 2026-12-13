/**
 * Career Report Detail Page - Placeholder
 */

import { useParams } from 'react-router-dom';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Badge } from '../../../components/common/Badge';

export function CareerReportDetailPage() {
  const { reportId } = useParams();

  return (
    <div className="w-full max-w-4xl mx-auto">
      <div className="mb-gutter-xl flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Career Report</h1>
        <div className="flex items-center gap-gutter-sm">
          <Badge variant="primary" size="sm">{reportId || 'Latest'}</Badge>
        </div>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader title="Report Details" subtitle="Executive readiness report" />
        <CardContent>
          <div className="text-center py-gutter-xl">
            <div className="w-24 h-24 mx-auto mb-gutter-lg rounded-full bg-light-primary-container flex items-center justify-center">
              <span className="material-symbols-outlined text-[48px] text-light-primary">description</span>
            </div>
            <h3 className="font-headline text-headline-md text-light-on-surface">Report Not Found</h3>
            <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm max-w-md mx-auto">
              This report doesn't exist or hasn't been generated yet.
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