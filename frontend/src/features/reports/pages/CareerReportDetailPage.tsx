/**
 * Career Report Detail Page
 * Renders the full executive readiness report, strengths, gaps, top actions, and per-stage sections.
 */

import { Link, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Badge, StatusBadge } from '../../../components/common/Badge';
import { ProgressBar } from '../../../components/common/Progress';
import { useSessionContext } from '../../../hooks/useSessionContext';
import { api } from '../../../services/api/client';

export function CareerReportDetailPage() {
  const { reportId } = useParams<{ reportId: string }>();
  const { sessionId } = useSessionContext();
  const targetSession = reportId && reportId !== 'latest' ? reportId : sessionId;

  const { data, isLoading, error } = useQuery({
    queryKey: ['report-detail', targetSession],
    queryFn: () => api.reports.get(targetSession),
    enabled: Boolean(targetSession),
    retry: false,
  });

  const report = data?.report;

  const handleDownloadJson = () => {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `careertwin-report-${data?.session_id || 'latest'}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="w-full max-w-4xl mx-auto space-y-gutter-lg">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-md">
        <div>
          <h1 className="font-headline text-headline-lg text-light-on-surface">Career Readiness Report</h1>
          <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
            {data?.session_id ? `Session: ${data.session_id}` : `Report: ${reportId || 'latest'}`}
          </p>
        </div>
        <div className="flex gap-gutter-sm">
          {report && (
            <Button variant="secondary" size="sm" onClick={handleDownloadJson}>
              Export JSON
            </Button>
          )}
          <Link to="/reports">
            <Button variant="primary" size="sm">Back to Library</Button>
          </Link>
        </div>
      </div>

      {isLoading ? (
        <Card variant="elevated" padding="lg">
          <CardContent>
            <p className="text-body-md text-light-on-surface-variant">Loading report...</p>
          </CardContent>
        </Card>
      ) : error || !report ? (
        <Card variant="elevated" padding="lg">
          <CardContent className="text-center py-gutter-xl">
            <p className="text-body-md text-light-on-surface-variant">
              No report found for this session. Generate one from the Report Library.
            </p>
            <Link to="/reports">
              <Button variant="primary" className="mt-gutter-md">Go to Report Library</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <>
          <Card variant="elevated" padding="lg">
            <CardHeader
              title={report.candidate_name}
              subtitle="Executive Summary"
              badge={<Badge variant="primary">Readiness {Math.round(report.overall_readiness)}/100</Badge>}
            />
            <CardContent className="space-y-gutter-md">
              <ProgressBar value={report.overall_readiness} />
              <p className="text-body-md text-light-on-surface">{report.executive_summary}</p>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-gutter-md pt-gutter-sm">
                <div>
                  <h4 className="font-headline text-title-sm text-light-on-surface mb-1">Strengths</h4>
                  <ul className="list-disc pl-5 text-body-sm text-light-on-surface-variant space-y-1">
                    {report.strengths.map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
                <div>
                  <h4 className="font-headline text-title-sm text-light-on-surface mb-1">Gaps</h4>
                  <ul className="list-disc pl-5 text-body-sm text-light-on-surface-variant space-y-1">
                    {report.gaps.map((g, i) => <li key={i}>{g}</li>)}
                  </ul>
                </div>
                <div>
                  <h4 className="font-headline text-title-sm text-light-on-surface mb-1">Top Actions</h4>
                  <ul className="list-disc pl-5 text-body-sm text-light-on-surface-variant space-y-1">
                    {report.top_actions.map((a, i) => <li key={i}>{a}</li>)}
                  </ul>
                </div>
              </div>
            </CardContent>
          </Card>

          {report.sections.map((section) => (
            <Card key={section.stage} variant="elevated" padding="lg">
              <CardHeader
                title={section.stage.replace(/_/g, ' ').toUpperCase()}
                subtitle={section.reason || undefined}
                badge={
                  <StatusBadge
                    label={section.status}
                    variant={section.status === 'complete' ? 'verified' : 'warning'}
                  />
                }
              />
              <CardContent className="space-y-gutter-sm">
                <p className="text-body-md text-light-on-surface">{section.summary}</p>
                {section.findings.length > 0 && (
                  <ul className="list-disc pl-5 text-body-sm text-light-on-surface-variant space-y-1">
                    {section.findings.map((f, i) => <li key={i}>{f}</li>)}
                  </ul>
                )}
              </CardContent>
            </Card>
          ))}
        </>
      )}
    </div>
  );
}
