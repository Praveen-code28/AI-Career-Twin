/**
 * Career Twin Page
 * Generate and inspect the user's digital Career Twin against a target role.
 */

import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { Badge, StatusBadge } from '../../../components/common/Badge';
import { ProgressBar } from '../../../components/common/Progress';
import { useToast } from '../../../components/feedback/Toaster';
import { useSessionContext } from '../../../hooks/useSessionContext';
import { api } from '../../../services/api/client';
import type { CareerTwin } from '../../../types/api';

export function CareerTwinPage() {
  const { sessionId, setSessionId, targetRole: defaultRole } = useSessionContext();
  const { success: toastSuccess, error: toastError } = useToast();

  const [targetRole, setTargetRole] = useState(defaultRole || '');
  const [industry, setIndustry] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [includeTrends, setIncludeTrends] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedTwin, setGeneratedTwin] = useState<CareerTwin | null>(null);

  const { data: existingData, isLoading } = useQuery({
    queryKey: ['career-twin', sessionId],
    queryFn: () => api.career.getCareerTwin(sessionId as string),
    enabled: Boolean(sessionId),
    retry: false,
  });

  const twin = generatedTwin || existingData?.career_twin || null;

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    const role = (targetRole || defaultRole).trim();
    if (!role) {
      toastError('Target role required', 'Enter the role you want to simulate.');
      return;
    }
    setIsGenerating(true);
    try {
      const res = await api.career.generateTwin({
        session_id: sessionId,
        target_role: role,
        industry: industry.trim() || undefined,
        job_description: jobDescription.trim() || undefined,
        include_trends: includeTrends,
      });
      setSessionId(res.session_id);
      setGeneratedTwin(res.career_twin);
      toastSuccess('Career Twin ready', `Match score: ${Math.round(res.career_twin.match_score)}%`);
    } catch (err: unknown) {
      const msg = (err as { message?: string })?.message || 'Failed to generate Career Twin.';
      toastError('Generation failed', msg);
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <div className="w-full max-w-5xl mx-auto space-y-gutter-lg">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-md">
        <div>
          <h1 className="font-headline text-headline-lg text-light-on-surface">My Career Twin</h1>
          <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
            Weighted skill-gap analysis, readiness trajectory, and role-fit simulation.
          </p>
        </div>
        <div className="flex gap-gutter-sm">
          <Link to="/future-skills">
            <Button variant="secondary" size="sm">Future Skills</Button>
          </Link>
          <Link to="/roadmap">
            <Button variant="primary" size="sm">Build Roadmap</Button>
          </Link>
        </div>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Simulate Target Role"
          subtitle="Computes deterministic gap math against canonical role requirements"
          badge={<StatusBadge label="Grounded Taxonomy" variant="verified" />}
        />
        <CardContent>
          <form onSubmit={handleGenerate} className="space-y-gutter-md">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <Input
                label="Target Role"
                placeholder="e.g., Machine Learning Engineer"
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
              />
              <Input
                label="Industry (optional)"
                placeholder="e.g., FinTech, AI Infrastructure"
                value={industry}
                onChange={(e) => setIndustry(e.target.value)}
              />
            </div>

            <div>
              <label className="block text-label-md text-light-on-surface mb-gutter-sm">
                Job Description (optional)
              </label>
              <textarea
                rows={3}
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
                className="w-full rounded border border-light-outline-variant bg-light-surface text-light-on-surface placeholder:text-light-outline px-gutter-md py-gutter-sm focus:outline-none focus:ring-1 focus:ring-light-primary focus:border-light-primary"
                placeholder="Optional job description to sharpen role weights..."
              />
            </div>

            <div className="flex items-center justify-between flex-wrap gap-gutter-md">
              <label className="inline-flex items-center gap-gutter-sm cursor-pointer">
                <input
                  type="checkbox"
                  checked={includeTrends}
                  onChange={(e) => setIncludeTrends(e.target.checked)}
                  className="w-4 h-4 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
                />
                <span className="font-body text-body-sm text-light-on-surface">Include future skill trends</span>
              </label>

              <Button type="submit" variant="with-icon" loading={isGenerating}>
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">auto_awesome</span>
                {twin ? 'Refresh Career Twin' : 'Generate Career Twin'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {isLoading && !twin ? (
        <Card variant="elevated" padding="lg">
          <CardContent>
            <p className="text-body-md text-light-on-surface-variant">Loading your Career Twin...</p>
          </CardContent>
        </Card>
      ) : twin ? (
        <div className="space-y-gutter-lg">
          <Card variant="elevated" padding="lg">
            <CardHeader
              title={twin.target_role}
              subtitle="Readiness & Role Match"
              badge={<Badge variant="primary" className="uppercase">{twin.readiness}</Badge>}
            />
            <CardContent className="space-y-gutter-md">
              <div className="flex justify-between text-body-md">
                <span className="text-light-on-surface-variant">Overall Match Score</span>
                <span className="font-headline text-title-md text-light-primary">{Math.round(twin.match_score)}%</span>
              </div>
              <ProgressBar value={twin.match_score} />

              <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg pt-gutter-md">
                <div>
                  <h4 className="font-headline text-title-sm text-light-on-surface mb-gutter-sm">Strengths</h4>
                  <ul className="list-disc pl-5 space-y-1 text-body-sm text-light-on-surface-variant">
                    {twin.strengths.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h4 className="font-headline text-title-sm text-light-on-surface mb-gutter-sm">Recommendations</h4>
                  <ul className="list-disc pl-5 space-y-1 text-body-sm text-light-on-surface-variant">
                    {twin.recommendations.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card variant="elevated" padding="lg">
            <CardHeader title={`Skill Gaps (${twin.gaps.length})`} subtitle="Prioritized by role weight" />
            <CardContent className="space-y-gutter-sm">
              {twin.gaps.length === 0 ? (
                <p className="text-body-sm text-light-on-surface-variant">No material skill gaps found.</p>
              ) : (
                twin.gaps.map((gap) => (
                  <div
                    key={gap.skill}
                    className="flex flex-wrap items-center justify-between gap-gutter-sm p-gutter-sm rounded border border-light-outline-variant"
                  >
                    <div>
                      <span className="font-headline text-title-sm text-light-on-surface">{gap.skill}</span>
                      <span className="text-body-sm text-light-on-surface-variant ml-gutter-sm">
                        {gap.current_level} → {gap.required_level}
                      </span>
                    </div>
                    <Badge variant={gap.priority === 'critical' || gap.priority === 'high' ? 'warning' : 'secondary'}>
                      {gap.priority}
                    </Badge>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      ) : null}
    </div>
  );
}
