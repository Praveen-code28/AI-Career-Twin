/**
 * Live Interview Page - Placeholder
 */

import { useParams } from 'react-router-dom';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { ProgressBar } from '../../../components/common/Progress';
import { Badge } from '../../../components/common/Badge';

export function LiveInterviewPage() {
  const { interviewId } = useParams();

  return (
    <div className="w-full max-w-3xl mx-auto">
      <div className="mb-gutter-xl flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Live Interview</h1>
        <div className="flex items-center gap-gutter-sm">
          <Badge variant="secondary" size="sm">Technical</Badge>
          <Badge variant="neutral" size="sm">Mid</Badge>
        </div>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Interview Session"
          subtitle={`Session: ${interviewId}`}
        />
        <CardContent>
          <div className="text-center py-gutter-xl">
            <div className="w-24 h-24 mx-auto mb-gutter-lg rounded-full bg-light-primary-container flex items-center justify-center">
              <span className="material-symbols-outlined text-[48px] text-light-primary">mic</span>
            </div>
            <h3 className="font-headline text-headline-md text-light-on-surface">Interview Not Started</h3>
            <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm max-w-md mx-auto">
              This interview session doesn't exist or has been completed. Start a new interview from the Interview Studio.
            </p>
            <Button variant="with-icon" size="lg" className="mt-gutter-lg">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">add</span>
              Start New Interview
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}