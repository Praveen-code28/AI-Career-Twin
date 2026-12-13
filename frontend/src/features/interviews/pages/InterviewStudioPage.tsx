/**
 * Interview Studio Page - Placeholder
 */

import { Link } from 'react-router-dom';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Badge } from '../../../components/common/Badge';

export function InterviewStudioPage() {
  return (
    <div className="w-full max-w-4xl mx-auto">
      <div className="mb-gutter-xl flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Interview Studio</h1>
        <Link to="/interviews/configure">
          <Button variant="with-icon">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">add</span>
            New Interview
          </Button>
        </Link>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader title="Interview History" subtitle="Your past interview sessions and results" />
        <CardContent>
          <div className="text-center py-gutter-xl">
            <div className="w-24 h-24 mx-auto mb-gutter-lg rounded-full bg-light-primary-container flex items-center justify-center">
              <span className="material-symbols-outlined text-[48px] text-light-primary">mic</span>
            </div>
            <h3 className="font-headline text-headline-md text-light-on-surface">No Interviews Yet</h3>
            <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm max-w-md mx-auto">
              Start your first mock interview to practice technical, behavioral, and system design questions.
            </p>
            <Link to="/interviews/configure">
              <Button variant="with-icon" size="lg" className="mt-gutter-lg">
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">add</span>
                Configure Interview
              </Button>
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}