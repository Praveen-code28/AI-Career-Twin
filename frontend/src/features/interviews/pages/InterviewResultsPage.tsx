/**
 * Interview Results Page - Placeholder
 */

import { useParams } from 'react-router-dom';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Badge } from '../../../components/common/Badge';
import { ProgressBar } from '../../../components/common/Progress';

export function InterviewResultsPage() {
  const { interviewId } = useParams();

  return (
    <div className="w-full max-w-3xl mx-auto">
      <div className="mb-gutter-xl flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Interview Results</h1>
        <div className="flex items-center gap-gutter-sm">
          <Badge variant="success" size="sm">Completed</Badge>
        </div>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Interview Scorecard"
          subtitle={`Session: ${interviewId}`}
        />
        <CardContent>
          <div className="text-center py-gutter-xl">
            <div className="w-24 h-24 mx-auto mb-gutter-lg rounded-full bg-light-primary-container flex items-center justify-center">
              <span className="material-symbols-outlined text-[48px] text-light-primary">assignment_turned_in</span>
            </div>
            <h3 className="font-headline text-headline-md text-light-on-surface">Results Not Available</h3>
            <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm max-w-md mx-auto">
              This interview session doesn't exist or results haven't been generated yet.
            </p>
            <div className="flex flex-col sm:flex-row gap-gutter-md justify-center mt-gutter-lg">
              <Button variant="with-icon" size="lg">
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">mic</span>
                Start New Interview
              </Button>
              <Button variant="secondary" size="lg">
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">history</span>
                View History
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}