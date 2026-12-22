/**
 * Resume Analysis Results Page
 * Displays detailed parsed resume structure, ATS subscores, and skill inventory.
 */

import { Link, useLocation, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Badge, StatusBadge } from '../../../components/common/Badge';
import { ProgressBar } from '../../../components/common/Progress';
import { useSessionContext } from '../../../hooks/useSessionContext';
import { api } from '../../../services/api/client';
import type { UploadResumeResponse } from '../../../types/api';

export function ResumeAnalysisPage() {
  const { resumeId } = useParams();
  const location = useLocation();
  const { sessionId } = useSessionContext();
  const stateResult = (location.state as { uploadResult?: UploadResumeResponse } | null)?.uploadResult;

  const { data: memoryData, isLoading } = useQuery({
    queryKey: ['memory', 'resume', sessionId],
    queryFn: () => api.profile.getMemory({ session_id: sessionId, limit: 20 }),
    enabled: !stateResult && Boolean(sessionId),
  });

  if (stateResult) {
    const { analysis, upload } = stateResult;
    const { resume, ats, skills, warnings } = analysis;

    return (
      <div className="w-full max-w-5xl mx-auto space-y-gutter-lg">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-md">
          <div>
            <h1 className="font-headline text-headline-lg text-light-on-surface">
              {resume.candidate_name || 'Resume Analysis'}
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
              {upload.filename ? `${upload.filename} • ` : ''}Resume ID: {stateResult.resume_id}
            </p>
          </div>
          <div className="flex gap-gutter-sm">
            <Link to="/resume-intelligence">
              <Button variant="secondary" size="sm">Upload New</Button>
            </Link>
            <Link to="/ats-match">
              <Button variant="primary" size="sm">Match Job Description</Button>
            </Link>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-gutter-md">
          <Card variant="elevated" padding="md">
            <CardContent>
              <p className="text-label-md text-light-on-surface-variant">ATS Score</p>
              <p className="font-headline text-display-sm text-light-primary mt-1">{Math.round(ats.overall)}/100</p>
              <ProgressBar value={ats.overall} className="mt-2" />
            </CardContent>
          </Card>
          <Card variant="elevated" padding="md">
            <CardContent>
              <p className="text-label-md text-light-on-surface-variant">Keyword Coverage</p>
              <p className="font-headline text-display-sm text-light-on-surface mt-1">{Math.round(ats.keyword_coverage)}%</p>
              <ProgressBar value={ats.keyword_coverage} className="mt-2" />
            </CardContent>
          </Card>
          <Card variant="elevated" padding="md">
            <CardContent>
              <p className="text-label-md text-light-on-surface-variant">Skills Detected</p>
              <p className="font-headline text-display-sm text-light-on-surface mt-1">{skills.total}</p>
              <p className="text-body-sm text-light-on-surface-variant mt-1">{skills.groups.length} categories</p>
            </CardContent>
          </Card>
        </div>

        {Object.keys(ats.subscores).length > 0 && (
          <Card variant="elevated" padding="lg">
            <CardHeader title="ATS Subscores" subtitle="Deterministic scoring dimensions" />
            <CardContent className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              {Object.entries(ats.subscores).map(([name, score]) => (
                <div key={name} className="space-y-1">
                  <div className="flex justify-between text-body-sm">
                    <span className="capitalize text-light-on-surface-variant">{name.replace(/_/g, ' ')}</span>
                    <span className="font-semibold text-light-on-surface">{Math.round(score)}/100</span>
                  </div>
                  <ProgressBar value={score} />
                </div>
              ))}
            </CardContent>
          </Card>
        )}

        <Card variant="elevated" padding="lg">
          <CardHeader title="Skill Groups" subtitle="Normalized against canonical taxonomy" />
          <CardContent className="space-y-gutter-md">
            {skills.groups.map((group) => (
              <div key={group.category}>
                <h4 className="text-label-md text-light-on-surface capitalize mb-gutter-xs">
                  {group.category.replace(/_/g, ' ')}
                </h4>
                <div className="flex flex-wrap gap-gutter-xs">
                  {group.skills.map((skill) => (
                    <Badge key={skill.name} variant="secondary">
                      {skill.name}{skill.proficiency ? ` (${skill.proficiency})` : ''}
                    </Badge>
                  ))}
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        {resume.experience.length > 0 && (
          <Card variant="elevated" padding="lg">
            <CardHeader title="Experience" />
            <CardContent className="space-y-gutter-md">
              {resume.experience.map((exp, idx) => (
                <div key={idx} className="pb-gutter-md border-b last:border-b-0 border-light-outline-variant">
                  <div className="flex flex-wrap justify-between gap-2">
                    <h4 className="font-headline text-title-sm text-light-on-surface">
                      {exp.title} — {exp.company}
                    </h4>
                    <span className="text-body-sm text-light-on-surface-variant">
                      {exp.start_date} – {exp.end_date || 'Present'}
                    </span>
                  </div>
                  <p className="text-body-sm text-light-on-surface-variant mt-1">{exp.description}</p>
                </div>
              ))}
            </CardContent>
          </Card>
        )}

        {(ats.recommendations.length > 0 || warnings.length > 0) && (
          <Card variant="elevated" padding="lg">
            <CardHeader title="Recommendations & Notes" />
            <CardContent className="space-y-gutter-md">
              {ats.recommendations.length > 0 && (
                <ul className="list-disc pl-5 space-y-1 text-body-sm text-light-on-surface">
                  {ats.recommendations.map((rec, i) => (
                    <li key={i}>{rec}</li>
                  ))}
                </ul>
              )}
              {warnings.length > 0 && (
                <div className="p-gutter-sm rounded bg-light-warning-container text-light-on-warning-container text-body-sm">
                  {warnings.join(' ')}
                </div>
              )}
            </CardContent>
          </Card>
        )}
      </div>
    );
  }

  return (
    <div className="w-full max-w-4xl mx-auto space-y-gutter-lg">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-md">
        <div>
          <h1 className="font-headline text-headline-lg text-light-on-surface">Resume Analysis</h1>
          <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
            {resumeId ? `Resume ID: ${resumeId}` : 'Recent resume insights and episodic memory'}
          </p>
        </div>
        <Link to="/resume-intelligence">
          <Button variant="primary" size="sm">Upload Resume</Button>
        </Link>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Recorded Resume Signals"
          subtitle={sessionId ? `Session: ${sessionId}` : 'No active session yet'}
          badge={<StatusBadge label={isLoading ? 'Loading' : 'Memory'} variant="verified" />}
        />
        <CardContent>
          {isLoading ? (
            <p className="text-body-md text-light-on-surface-variant">Loading recorded resume signals...</p>
          ) : memoryData && memoryData.items.length > 0 ? (
            <ul className="space-y-gutter-sm">
              {memoryData.items.map((item) => (
                <li key={item.id} className="p-gutter-md rounded border border-light-outline-variant">
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <Badge variant="secondary">{item.kind}</Badge>
                    <span className="text-label-sm text-light-on-surface-variant">{item.agent}</span>
                  </div>
                  <p className="text-body-sm text-light-on-surface">{item.content}</p>
                </li>
              ))}
            </ul>
          ) : (
            <div className="text-center py-gutter-xl">
              <p className="font-body text-body-md text-light-on-surface-variant">
                Upload a resume in Resume Intelligence to inspect the full structured breakdown.
              </p>
              <Link to="/resume-intelligence">
                <Button variant="primary" className="mt-gutter-md">Go to Resume Intelligence</Button>
              </Link>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
