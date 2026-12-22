/**
 * Company Match & Research Page
 * Research a target company's engineering culture, interview loop, and role fit.
 */

import { useState } from 'react';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { Badge, StatusBadge } from '../../../components/common/Badge';
import { ProgressBar } from '../../../components/common/Progress';
import { useToast } from '../../../components/feedback/Toaster';
import { useSessionContext } from '../../../hooks/useSessionContext';
import { api } from '../../../services/api/client';
import type { CompanyAnalysis } from '../../../types/api';

export function CompanyMatchPage() {
  const { sessionId, setSessionId, targetRole: defaultRole } = useSessionContext();
  const { success: toastSuccess, error: toastError } = useToast();

  const [company, setCompany] = useState('');
  const [role, setRole] = useState(defaultRole || '');
  const [industry, setIndustry] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [analysis, setAnalysis] = useState<CompanyAnalysis | null>(null);

  const handleResearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!company.trim() || !(role || defaultRole).trim()) {
      toastError('Missing details', 'Provide both a company name and target role.');
      return;
    }
    setIsLoading(true);
    try {
      const res = await api.company.match({
        session_id: sessionId,
        company: company.trim(),
        role: (role || defaultRole).trim(),
        industry: industry.trim() || undefined,
        job_description: jobDescription.trim() || undefined,
      });
      setSessionId(res.session_id);
      setAnalysis(res.analysis);
      toastSuccess('Company research ready', `${res.analysis.profile.name} fit: ${Math.round(res.analysis.fit.overall_fit)}%`);
    } catch (err: unknown) {
      const msg = (err as { message?: string })?.message || 'Failed to research company.';
      toastError('Research failed', msg);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="w-full max-w-5xl mx-auto space-y-gutter-lg">
      <div>
        <h1 className="font-headline text-headline-lg text-light-on-surface">Company Match &amp; Research</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
          Inspect likely interview loops, engineering culture signals, and a tailored preparation plan.
        </p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Research Target Company"
          subtitle="Grounded catalog priors combined with role-specific preparation"
          badge={<StatusBadge label="Grounded Priors" variant="verified" />}
        />
        <CardContent>
          <form onSubmit={handleResearch} className="space-y-gutter-md">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md">
              <Input
                label="Company Name"
                placeholder="e.g., Stripe, Anthropic, Google"
                value={company}
                onChange={(e) => setCompany(e.target.value)}
              />
              <Input
                label="Target Role"
                placeholder="e.g., Staff Backend Engineer"
                value={role}
                onChange={(e) => setRole(e.target.value)}
              />
              <Input
                label="Industry (optional)"
                placeholder="e.g., Payments, AI"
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
                placeholder="Paste job description for sharper fit scoring..."
              />
            </div>

            <Button type="submit" variant="with-icon" loading={isLoading}>
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">business</span>
              Run Company Match
            </Button>
          </form>
        </CardContent>
      </Card>

      {analysis && (
        <div className="space-y-gutter-lg">
          <Card variant="elevated" padding="lg">
            <CardHeader
              title={analysis.profile.name}
              subtitle={`${analysis.profile.industry} • ${analysis.profile.size}`}
              badge={<Badge variant="primary">Fit {Math.round(analysis.fit.overall_fit)}%</Badge>}
            />
            <CardContent className="space-y-gutter-md">
              <p className="text-body-md text-light-on-surface">{analysis.profile.description}</p>
              <p className="text-body-sm text-light-on-surface-variant">{analysis.fit.summary}</p>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md pt-gutter-sm">
                <div>
                  <div className="flex justify-between text-body-sm mb-1">
                    <span>Skill Alignment</span>
                    <span>{Math.round(analysis.fit.skill_alignment)}%</span>
                  </div>
                  <ProgressBar value={analysis.fit.skill_alignment} />
                </div>
                <div>
                  <div className="flex justify-between text-body-sm mb-1">
                    <span>Culture Alignment</span>
                    <span>{Math.round(analysis.fit.culture_alignment)}%</span>
                  </div>
                  <ProgressBar value={analysis.fit.culture_alignment} />
                </div>
                <div>
                  <div className="flex justify-between text-body-sm mb-1">
                    <span>Growth Potential</span>
                    <span>{Math.round(analysis.fit.growth_potential)}%</span>
                  </div>
                  <ProgressBar value={analysis.fit.growth_potential} />
                </div>
              </div>

              {analysis.profile.tech_stack.length > 0 && (
                <div>
                  <h4 className="text-label-md text-light-on-surface mb-gutter-xs">Tech Stack</h4>
                  <div className="flex flex-wrap gap-gutter-xs">
                    {analysis.profile.tech_stack.map((tech) => (
                      <Badge key={tech} variant="secondary">{tech}</Badge>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          <Card variant="elevated" padding="lg">
            <CardHeader
              title="Likely Interview Loop"
              subtitle={`Difficulty: ${analysis.interview_pattern.difficulty}`}
            />
            <CardContent className="space-y-gutter-md">
              <div className="flex flex-wrap gap-gutter-xs">
                {analysis.interview_pattern.typical_rounds.map((r) => (
                  <Badge key={r} variant="primary">{r}</Badge>
                ))}
              </div>
              {analysis.preparation_plan.length > 0 && (
                <div className="space-y-gutter-sm pt-gutter-sm">
                  <h4 className="font-headline text-title-sm text-light-on-surface">Preparation Plan</h4>
                  {analysis.preparation_plan.map((step, i) => (
                    <div key={i} className="p-gutter-md rounded border border-light-outline-variant">
                      <div className="flex justify-between gap-2">
                        <span className="font-headline text-title-sm text-light-on-surface">{step.phase}: {step.focus}</span>
                        <Badge variant="secondary">{step.estimated_hours}h</Badge>
                      </div>
                      <ul className="list-disc pl-5 mt-1 space-y-0.5 text-body-sm text-light-on-surface-variant">
                        {step.actions.map((action, j) => (
                          <li key={j}>{action}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
