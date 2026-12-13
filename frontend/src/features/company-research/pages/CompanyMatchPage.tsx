/**
 * Company Match Page - Placeholder
 */

import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { StatusBadge } from '../../../components/common/Badge';

export function CompanyMatchPage() {
  return (
    <div className="w-full max-w-4xl mx-auto">
      <div className="mb-gutter-xl">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Company Match & Research</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Research companies and analyze role fit</p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Company Research"
          subtitle="Analyze a company's profile, culture, interview patterns, and role fit"
          badge={<StatusBadge label="Cloud Preferred" variant="ai-generated" />}
        />
        <CardContent>
          <form className="space-y-gutter-lg">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <Input label="Company Name" placeholder="e.g., Google, Stripe, OpenAI" />
              <Input label="Role" placeholder="e.g., Senior ML Engineer" />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <Input label="Industry (optional)" placeholder="e.g., FinTech, AI/ML" />
              <Input label="Job Description (optional)" type="url" placeholder="https://..." />
            </div>

            <Button variant="with-icon" type="submit">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">search</span>
              Research Company
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}