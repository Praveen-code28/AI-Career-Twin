/**
 * Career Twin Page - Placeholder
 */

import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { StatusBadge } from '../../../components/common/Badge';

export function CareerTwinPage() {
  return (
    <div className="w-full max-w-4xl mx-auto">
      <div className="mb-gutter-xl">
        <h1 className="font-headline text-headline-lg text-light-on-surface">My Career Twin</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">View and manage your AI-powered career twin</p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Career Twin Overview"
          subtitle="Your AI-generated career analysis against your target role"
          badge={<StatusBadge label="AI Generated" variant="ai-generated" />}
        />
        <CardContent>
          <div className="text-center py-gutter-xl">
            <div className="w-24 h-24 mx-auto mb-gutter-lg rounded-full bg-light-primary-container flex items-center justify-center">
              <span className="material-symbols-outlined text-[48px] text-light-primary">psychology</span>
            </div>
            <h3 className="font-headline text-headline-md text-light-on-surface">Career Twin Not Generated</h3>
            <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm max-w-md mx-auto">
              Generate your Career Twin to see personalized skill gaps, readiness scores, and recommendations.
            </p>
            <Button variant="with-icon" size="lg" className="mt-gutter-lg">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">psychology</span>
              Generate Career Twin
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}