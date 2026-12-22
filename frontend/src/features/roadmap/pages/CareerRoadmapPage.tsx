/**
 * Career Roadmap Page
 * Generates and displays a time-boxed learning roadmap within a weekly hour budget.
 */

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { Badge, StatusBadge } from '../../../components/common/Badge';
import { useToast } from '../../../components/feedback/Toaster';
import { useSessionContext } from '../../../hooks/useSessionContext';
import { api } from '../../../services/api/client';
import type { Roadmap } from '../../../types/api';

export function CareerRoadmapPage() {
  const { sessionId, setSessionId, targetRole: defaultRole } = useSessionContext();
  const { success: toastSuccess, error: toastError } = useToast();

  const [targetRole, setTargetRole] = useState(defaultRole || '');
  const [horizonWeeks, setHorizonWeeks] = useState(8);
  const [hoursPerWeek, setHoursPerWeek] = useState(10);
  const [isGenerating, setIsGenerating] = useState(false);
  const [generated, setGenerated] = useState<Roadmap | null>(null);

  const { data: existing, isLoading } = useQuery({
    queryKey: ['roadmap', sessionId],
    queryFn: () => api.roadmap.get(sessionId),
    enabled: Boolean(sessionId),
    retry: false,
  });

  const roadmap = generated || existing?.roadmap || null;

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsGenerating(true);
    try {
      const res = await api.roadmap.generate({
        session_id: sessionId,
        target_role: (targetRole || defaultRole).trim() || undefined,
        horizon_weeks: horizonWeeks,
        hours_per_week: hoursPerWeek,
      });
      setSessionId(res.session_id);
      setGenerated(res.roadmap);
      toastSuccess('Roadmap generated', `${res.roadmap.phases.length} phases within ${res.roadmap.total_hours} hours`);
    } catch (err: unknown) {
      const msg = (err as { message?: string })?.message || 'Failed to generate roadmap.';
      toastError('Generation failed', msg);
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <div className="w-full max-w-5xl mx-auto space-y-gutter-lg">
      <div>
        <h1 className="font-headline text-headline-lg text-light-on-surface">Career Roadmap</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
          Personalized, time-boxed learning phases and milestones aligned with your weekly hour budget.
        </p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Configure Roadmap"
          subtitle="Enforces a hard weekly hour budget across all phases"
          badge={<StatusBadge label="Budget Feasible" variant="verified" />}
        />
        <CardContent>
          <form onSubmit={handleGenerate} className="grid grid-cols-1 sm:grid-cols-4 gap-gutter-md items-end">
            <Input
              label="Target Role"
              placeholder="e.g., ML Engineer"
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
            />
            <Input
              label="Horizon (weeks)"
              type="number"
              min={1}
              max={52}
              value={horizonWeeks}
              onChange={(e) => setHorizonWeeks(Number(e.target.value) || 8)}
            />
            <Input
              label="Hours / Week"
              type="number"
              min={1}
              max={60}
              value={hoursPerWeek}
              onChange={(e) => setHoursPerWeek(Number(e.target.value) || 10)}
            />
            <Button type="submit" variant="with-icon" loading={isGenerating}>
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">route</span>
              {roadmap ? 'Regenerate' : 'Generate'}
            </Button>
          </form>
        </CardContent>
      </Card>

      {isLoading && !roadmap ? (
        <Card variant="elevated" padding="lg">
          <CardContent>
            <p className="text-body-md text-light-on-surface-variant">Loading roadmap...</p>
          </CardContent>
        </Card>
      ) : roadmap ? (
        <div className="space-y-gutter-lg">
          <Card variant="elevated" padding="lg">
            <CardHeader
              title={roadmap.target_role}
              subtitle={`${roadmap.horizon_weeks} weeks • ${roadmap.hours_per_week} hrs/week`}
              badge={<Badge variant="primary">{roadmap.total_hours} Total Hours</Badge>}
            />
            <CardContent className="space-y-gutter-md">
              {roadmap.phases.map((phase) => (
                <div key={phase.order} className="p-gutter-md rounded border border-light-outline-variant space-y-gutter-sm">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="font-headline text-title-md text-light-on-surface">
                      Phase {phase.order}: {phase.name}
                    </h3>
                    <Badge variant="secondary">{phase.duration_weeks}w • {phase.estimated_hours}h</Badge>
                  </div>
                  {phase.objectives.length > 0 && (
                    <ul className="list-disc pl-5 text-body-sm text-light-on-surface-variant space-y-0.5">
                      {phase.objectives.map((obj, i) => <li key={i}>{obj}</li>)}
                    </ul>
                  )}
                  {phase.skills.length > 0 && (
                    <div className="flex flex-wrap gap-gutter-xs">
                      {phase.skills.map((s) => <Badge key={s} variant="primary">{s}</Badge>)}
                    </div>
                  )}
                </div>
              ))}
            </CardContent>
          </Card>

          {roadmap.milestones.length > 0 && (
            <Card variant="elevated" padding="lg">
              <CardHeader title="Milestones" />
              <CardContent className="space-y-gutter-sm">
                {roadmap.milestones.map((m, i) => (
                  <div key={i} className="flex items-start justify-between gap-gutter-md p-gutter-sm rounded border border-light-outline-variant">
                    <div>
                      <p className="font-headline text-title-sm text-light-on-surface">{m.title}</p>
                      <p className="text-body-sm text-light-on-surface-variant">{m.outcome}</p>
                    </div>
                    <Badge variant="secondary">Week {m.week}</Badge>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </div>
      ) : null}
    </div>
  );
}
