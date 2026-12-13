/**
 * Future Skills Page - Placeholder
 */

import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { StatusBadge } from '../../../components/common/Badge';

export function FutureSkillsPage() {
  return (
    <div className="w-full max-w-4xl mx-auto">
      <div className="mb-gutter-xl">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Future Skills Intelligence</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Discover emerging skills and trends for your target role</p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Future Skills Analysis"
          subtitle="Identify skill gaps and emerging trends for your target role"
          badge={<StatusBadge label="Cloud Preferred" variant="ai-generated" />}
        />
        <CardContent>
          <form className="space-y-gutter-lg">
            <Input
              label="Target Role"
              placeholder="e.g., Machine Learning Engineer"
              defaultValue="Machine Learning Engineer"
            />

            <div>
              <label className="block text-label-md text-light-on-surface mb-gutter-sm">Focus Areas (optional)</label>
              <div className="flex flex-wrap gap-gutter-sm">
                {['GenAI', 'MLOps', 'LLMs', 'Computer Vision', 'NLP', 'Recommendation Systems', 'Time Series', 'Reinforcement Learning'].map((area) => (
                  <button key={area} type="button" className="px-gutter-md py-gutter-xs rounded border border-light-outline-variant text-light-on-surface-variant hover:border-light-primary hover:bg-light-surface-container-low transition-colors text-sm">
                    {area}
                  </button>
                ))}
              </div>
            </div>

            <Button variant="with-icon" type="submit">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">trending_up</span>
              Analyze Future Skills
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}