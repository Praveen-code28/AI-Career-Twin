/**
 * Future Skills Intelligence Page
 * Explore emerging skill signals, market impact, and affected competencies for a target role.
 */

import { useState } from 'react';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { Badge, StatusBadge } from '../../../components/common/Badge';
import { useToast } from '../../../components/feedback/Toaster';
import { useSessionContext } from '../../../hooks/useSessionContext';
import { api } from '../../../services/api/client';
import type { FutureTrends } from '../../../types/api';

export function FutureSkillsPage() {
  const { sessionId, setSessionId, targetRole: defaultRole } = useSessionContext();
  const { success: toastSuccess, error: toastError } = useToast();

  const [targetRole, setTargetRole] = useState(defaultRole || '');
  const [focusAreasText, setFocusAreasText] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [trends, setTrends] = useState<FutureTrends | null>(null);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    const role = (targetRole || defaultRole).trim();
    if (!role) {
      toastError('Target role required', 'Enter a target role to analyze future skill trends.');
      return;
    }
    setIsLoading(true);
    try {
      const focusAreas = focusAreasText
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
      const res = await api.career.futureSkills({
        session_id: sessionId,
        target_role: role,
        focus_areas: focusAreas.length > 0 ? focusAreas : undefined,
      });
      setSessionId(res.session_id);
      setTrends(res.trends);
      toastSuccess('Future skills analyzed', `${res.trends.trends.length} trend signals found.`);
    } catch (err: unknown) {
      const msg = (err as { message?: string })?.message || 'Failed to analyze future skills.';
      toastError('Analysis failed', msg);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="w-full max-w-5xl mx-auto space-y-gutter-lg">
      <div>
        <h1 className="font-headline text-headline-lg text-light-on-surface">Future Skills Intelligence</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
          Identify emerging industry shifts and the skills that will matter most over the next 12–24 months.
        </p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Trend Signal Analysis"
          subtitle="Grounded trend signals mapped to your target role"
          badge={<StatusBadge label="Role Intelligence" variant="verified" />}
        />
        <CardContent>
          <form onSubmit={handleAnalyze} className="space-y-gutter-md">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <Input
                label="Target Role"
                placeholder="e.g., Senior ML Engineer"
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
              />
              <Input
                label="Focus Areas (comma-separated, optional)"
                placeholder="e.g., MLOps, LLM Inference, Evaluation"
                value={focusAreasText}
                onChange={(e) => setFocusAreasText(e.target.value)}
              />
            </div>

            <Button type="submit" variant="with-icon" loading={isLoading}>
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">trending_up</span>
              Analyze Future Skills
            </Button>
          </form>
        </CardContent>
      </Card>

      {trends && (
        <div className="space-y-gutter-md">
          {trends.trends.map((trend, idx) => (
            <Card key={idx} variant="elevated" padding="lg">
              <CardHeader
                title={trend.signal}
                subtitle={`Timeframe: ${trend.timeframe}${trend.source ? ` • Source: ${trend.source}` : ''}`}
                badge={
                  <Badge variant={trend.impact === 'high' ? 'warning' : 'secondary'} className="uppercase">
                    {trend.impact} impact
                  </Badge>
                }
              />
              <CardContent>
                <div className="flex flex-wrap gap-gutter-xs">
                  {trend.affected_skills.map((skill) => (
                    <Badge key={skill} variant="primary">{skill}</Badge>
                  ))}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
