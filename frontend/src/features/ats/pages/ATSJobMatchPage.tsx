/**
 * ATS Job Match Page
 * Compare a resume against a target job description with deterministic keyword alignment.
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
import type { AnalyzeResumeResponse } from '../../../types/api';

export function ATSJobMatchPage() {
  const { sessionId, setSessionId, targetRole: defaultRole } = useSessionContext();
  const { success: toastSuccess, error: toastError } = useToast();

  const [targetRole, setTargetRole] = useState(defaultRole || '');
  const [jobDescription, setJobDescription] = useState('');
  const [resumeText, setResumeText] = useState('');
  const [allowCloud, setAllowCloud] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalyzeResumeResponse | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!jobDescription.trim() && !targetRole.trim()) {
      const msg = 'Provide a target role or paste a job description.';
      setError(msg);
      toastError('Missing input', msg);
      return;
    }
    setIsLoading(true);
    setError(null);
    try {
      const res = await api.resume.analyze({
        session_id: sessionId,
        target_role: targetRole.trim() || undefined,
        job_description: jobDescription.trim() || undefined,
        text: resumeText.trim() || undefined,
        allow_cloud: allowCloud,
      });
      setSessionId(res.session_id);
      setResult(res);
      toastSuccess('ATS analysis complete', `Match score: ${Math.round(res.report.overall)}/100`);
    } catch (err: unknown) {
      const msg = (err as { message?: string })?.message || 'Failed to run ATS analysis.';
      setError(msg);
      toastError('Analysis failed', msg);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="w-full max-w-5xl mx-auto space-y-gutter-lg">
      <div>
        <h1 className="font-headline text-headline-lg text-light-on-surface">ATS Job Match</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
          Benchmark your resume against a job description for keyword coverage and qualification gaps.
        </p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="ATS Analysis"
          subtitle="Uses your latest uploaded resume in the active session, or paste resume text below"
          badge={<StatusBadge label="Deterministic Scoring" variant="verified" />}
        />
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-gutter-lg">
            <Input
              label="Target Role"
              placeholder="e.g., Senior ML Engineer"
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
            />

            <div>
              <label className="block text-label-md text-light-on-surface mb-gutter-sm">Job Description</label>
              <textarea
                rows={7}
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
                className="w-full rounded border border-light-outline-variant bg-light-surface text-light-on-surface placeholder:text-light-outline px-gutter-md py-gutter-sm focus:outline-none focus:ring-1 focus:ring-light-primary focus:border-light-primary transition-state"
                placeholder="Paste the full job description here..."
              />
            </div>

            <div>
              <label className="block text-label-md text-light-on-surface mb-gutter-sm">
                Resume Text Override (optional if already uploaded)
              </label>
              <textarea
                rows={4}
                value={resumeText}
                onChange={(e) => setResumeText(e.target.value)}
                className="w-full rounded border border-light-outline-variant bg-light-surface text-light-on-surface placeholder:text-light-outline px-gutter-md py-gutter-sm focus:outline-none focus:ring-1 focus:ring-light-primary focus:border-light-primary transition-state"
                placeholder="Optionally paste resume text if you haven't uploaded a file yet..."
              />
            </div>

            <label className="inline-flex items-center gap-gutter-sm cursor-pointer">
              <input
                type="checkbox"
                checked={allowCloud}
                onChange={(e) => setAllowCloud(e.target.checked)}
                className="w-4 h-4 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
              />
              <span className="font-body text-body-sm text-light-on-surface">Allow redacted cloud fallback</span>
            </label>

            {error && (
              <div className="p-gutter-md rounded bg-light-error-container text-light-on-error-container text-body-sm">
                {error}
              </div>
            )}

            <div className="flex flex-col sm:flex-row gap-gutter-md pt-gutter-lg border-t border-light-outline-variant">
              <Button variant="with-icon" type="submit" loading={isLoading}>
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">troubleshoot</span>
                Run ATS Analysis
              </Button>
              <Button
                variant="secondary"
                type="button"
                onClick={() => {
                  setJobDescription('');
                  setResumeText('');
                  setError(null);
                }}
              >
                Clear
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {result && (
        <Card variant="elevated" padding="lg">
          <CardHeader
            title="ATS Match Report"
            subtitle={result.report.deterministic ? 'Deterministic keyword + experience scoring' : 'Hybrid analysis'}
            badge={<Badge variant="primary">Overall {Math.round(result.report.overall)}/100</Badge>}
          />
          <CardContent className="space-y-gutter-lg">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md">
              <div>
                <div className="flex justify-between text-body-sm mb-1">
                  <span>Overall Match</span>
                  <span className="font-semibold">{Math.round(result.report.overall)}%</span>
                </div>
                <ProgressBar value={result.report.overall} />
              </div>
              <div>
                <div className="flex justify-between text-body-sm mb-1">
                  <span>Keyword Alignment</span>
                  <span className="font-semibold">{Math.round(result.report.keyword_alignment)}%</span>
                </div>
                <ProgressBar value={result.report.keyword_alignment} />
              </div>
              <div>
                <div className="flex justify-between text-body-sm mb-1">
                  <span>Experience Alignment</span>
                  <span className="font-semibold">{Math.round(result.report.experience_alignment)}%</span>
                </div>
                <ProgressBar value={result.report.experience_alignment} />
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg">
              <div>
                <h4 className="font-headline text-title-sm text-light-on-surface mb-gutter-sm">
                  Matched Skills ({result.report.matched_skills.length})
                </h4>
                <div className="flex flex-wrap gap-gutter-xs">
                  {result.report.matched_skills.map((skill) => (
                    <Badge key={skill} variant="success">{skill}</Badge>
                  ))}
                </div>
              </div>
              <div>
                <h4 className="font-headline text-title-sm text-light-on-surface mb-gutter-sm">
                  Missing Skills ({result.report.missing_skills.length})
                </h4>
                <div className="flex flex-wrap gap-gutter-xs">
                  {result.report.missing_skills.length > 0 ? (
                    result.report.missing_skills.map((skill) => (
                      <Badge key={skill} variant="warning">{skill}</Badge>
                    ))
                  ) : (
                    <span className="text-body-sm text-light-on-surface-variant">No missing skills identified.</span>
                  )}
                </div>
              </div>
            </div>

            {result.report.recommendations.length > 0 && (
              <div>
                <h4 className="font-headline text-title-sm text-light-on-surface mb-gutter-sm">Recommendations</h4>
                <ul className="list-disc pl-5 space-y-1 text-body-sm text-light-on-surface-variant">
                  {result.report.recommendations.map((rec, i) => (
                    <li key={i}>{rec}</li>
                  ))}
                </ul>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
