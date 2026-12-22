/**
 * Project Audit Page
 * Audit public GitHub repositories across six engineering quality dimensions.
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
import type { PortfolioEvaluation } from '../../../types/api';

export function ProjectAuditPage() {
  const { sessionId, setSessionId, targetRole: defaultRole } = useSessionContext();
  const { success: toastSuccess, error: toastError } = useToast();

  const [reposInput, setReposInput] = useState('');
  const [targetRole, setTargetRole] = useState(defaultRole || '');
  const [isLoading, setIsLoading] = useState(false);
  const [portfolio, setPortfolio] = useState<PortfolioEvaluation | null>(null);

  const handleAudit = async (e: React.FormEvent) => {
    e.preventDefault();
    const repositories = reposInput
      .split(/[\n,]+/)
      .map((r) => r.trim())
      .filter(Boolean);

    if (repositories.length === 0) {
      toastError('Repositories required', 'Enter at least one GitHub repository (owner/repo or URL).');
      return;
    }

    setIsLoading(true);
    try {
      const res = await api.project.audit({
        session_id: sessionId,
        repositories,
        target_role: (targetRole || defaultRole).trim() || undefined,
      });
      setSessionId(res.session_id);
      setPortfolio(res.portfolio);
      toastSuccess('Portfolio audited', `Overall score: ${Math.round(res.portfolio.overall_score)}/100`);
    } catch (err: unknown) {
      const msg = (err as { message?: string })?.message || 'Failed to audit repositories.';
      toastError('Audit failed', msg);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="w-full max-w-5xl mx-auto space-y-gutter-lg">
      <div>
        <h1 className="font-headline text-headline-lg text-light-on-surface">Project Audit</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
          Evaluate your GitHub repositories across documentation, testing, CI/CD, structure, activity, and maintainability.
        </p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Audit GitHub Repositories"
          subtitle="Enter one or more repositories (e.g., owner/repo or https://github.com/owner/repo)"
          badge={<StatusBadge label="6-Dimension Rubric" variant="verified" />}
        />
        <CardContent>
          <form onSubmit={handleAudit} className="space-y-gutter-md">
            <div>
              <label className="block text-label-md text-light-on-surface mb-gutter-sm">
                Repositories (comma or newline separated)
              </label>
              <textarea
                rows={3}
                value={reposInput}
                onChange={(e) => setReposInput(e.target.value)}
                className="w-full rounded border border-light-outline-variant bg-light-surface text-light-on-surface placeholder:text-light-outline px-gutter-md py-gutter-sm focus:outline-none focus:ring-1 focus:ring-light-primary focus:border-light-primary"
                placeholder="tiangolo/fastapi, langchain-ai/langgraph"
              />
            </div>

            <Input
              label="Target Role (optional)"
              placeholder="e.g., Senior Backend Engineer"
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
            />

            <Button type="submit" variant="with-icon" loading={isLoading}>
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">code</span>
              Run Project Audit
            </Button>
          </form>
        </CardContent>
      </Card>

      {portfolio && (
        <div className="space-y-gutter-lg">
          <Card variant="elevated" padding="lg">
            <CardHeader
              title="Portfolio Summary"
              subtitle={`${portfolio.projects.length} project(s) audited`}
              badge={<Badge variant="primary">Score {Math.round(portfolio.overall_score)}/100</Badge>}
            />
            <CardContent className="space-y-gutter-md">
              <ProgressBar value={portfolio.overall_score} />
              <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg">
                <div>
                  <h4 className="font-headline text-title-sm text-light-on-surface mb-gutter-xs">Strengths</h4>
                  <ul className="list-disc pl-5 space-y-1 text-body-sm text-light-on-surface-variant">
                    {portfolio.strengths.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h4 className="font-headline text-title-sm text-light-on-surface mb-gutter-xs">Recommendations</h4>
                  <ul className="list-disc pl-5 space-y-1 text-body-sm text-light-on-surface-variant">
                    {portfolio.recommendations.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </CardContent>
          </Card>

          {portfolio.projects.map((project) => (
            <Card key={project.repo_name} variant="elevated" padding="lg">
              <CardHeader
                title={project.repo_name}
                subtitle={[project.language, project.stars !== undefined ? `${project.stars} ★` : null].filter(Boolean).join(' • ')}
                badge={
                  project.repo_url ? (
                    <a href={project.repo_url} target="_blank" rel="noreferrer" className="text-label-sm text-light-primary underline">
                      Open Repo
                    </a>
                  ) : undefined
                }
              />
              <CardContent className="space-y-gutter-md">
                <p className="text-body-sm text-light-on-surface">{project.summary}</p>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-gutter-md">
                  {Object.entries(project.quality).map(([dim, val]) => (
                    <div key={dim}>
                      <div className="flex justify-between text-label-sm mb-1">
                        <span className="capitalize">{dim}</span>
                        <span>{Math.round(val)}</span>
                      </div>
                      <ProgressBar value={val} />
                    </div>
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
