/**
 * Career Roadmap Page - Placeholder
 */

import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { StatusBadge } from '../../../components/common/Badge';
import { ProgressBar } from '../../../components/common/Progress';

export function CareerRoadmapPage() {
  return (
    <div className="w-full max-w-4xl mx-auto">
      <div className="mb-gutter-xl flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Career Roadmap</h1>
        <div className="flex items-center gap-gutter-sm">
          <StatusBadge label="Generated" variant="verified" />
        </div>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Learning Roadmap"
          subtitle="Your personalized time-boxed learning plan"
          badge={<StatusBadge label="AI Generated" variant="ai-generated" />}
        />
        <CardContent>
          <div className="text-center py-gutter-xl">
            <div className="w-24 h-24 mx-auto mb-gutter-lg rounded-full bg-light-primary-container flex items-center justify-center">
              <span className="material-symbols-outlined text-[48px] text-light-primary">route</span>
            </div>
            <h3 className="font-headline text-headline-md text-light-on-surface">No Roadmap Generated</h3>
            <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm max-w-md mx-auto">
              Generate a personalized learning roadmap based on your career twin analysis and skill gaps.
            </p>
            <Button variant="with-icon" size="lg" className="mt-gutter-lg">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">route</span>
              Generate Roadmap
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}