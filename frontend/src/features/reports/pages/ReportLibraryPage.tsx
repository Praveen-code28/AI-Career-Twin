/**
 * Report Library Page
 * Lists and generates executive career readiness reports.
 */

import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Badge, StatusBadge } from '../../../components/common/Badge';
import { ProgressBar } from '../../../components/common/Progress';
import { useToast } from '../../../components/feedback/Toaster';
import { useSessionContext } from '../../../hooks/useSessionContext';
import { api } from '../../../services/api/client';

export function ReportLibraryPage() {
  const queryClient = useQueryClient();
  const { sessionId, setSessionId } = useSessionContext();
  const { success: toastSuccess, error: toastError } = useToast();
  const [isGenerating, setIsGenerating] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ['reports', sessionId],
    queryFn: () => api.reports.get(sessionId),
    enabled: Boolean(sessionId),
    retry: false,
  });

  const report = data?.report ?? null;

  const handleGenerate = async () => {
    setIsGenerating(true);
    try {
      const res = await api.reports.generate({ session_id: sessionId });
      setSessionId(res.session_id);
      await queryClient.invalidateQueries({ queryKey: ['reports'] });
      toastSuccess('Report generated', `Overall readiness: ${Math.round(res.report.overall_readiness)}/100`);
    } catch (err: unknown) {
      const msg = (err as { message?: string })?.message || 'Failed to generate career report.';
      toastError('Generation failed', msg);
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <div className="w-full max-w-5xl mx-auto space-y-gutter-lg">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-md">
        <div>
          <h1 className="font-headline text-headline-lg text-light-on-surface">Report Library</h1>
          <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
            Synthesized, evidence-grounded career readiness reports across all completed stages.
          </p>
        </div>
        <Button variant="with-icon" onClick={handleGenerate} loading={isGenerating}>
          <span className="material-symbols-outlined text-[18px]" aria-hidden="true">summarize</span>
          {report ? 'Regenerate Report' : 'Generate Report'}
        </Button>
      </div>

      {isLoading ? (
        <Card variant="elevated" padding="lg">
          <CardContent>
            <p className="text-body-md text-light-on-surface-variant">Loading reports...</p>
          </CardContent>
        </Card>
      ) : report ? (
        <Card variant="elevated" padding="lg">
          <CardHeader
            title={`${report.candidate_name} — Readiness Report`}
            subtitle={data?.created_at ? `Generated ${new Date(data.created_at).toLocaleString()}` : `Session ${data?.session_id}`}
            badge={<Badge variant="primary">Readiness {Math.round(report.overall_readiness)}/100</Badge>}
          />
          <CardContent className="space-y-gutter-md">
            <ProgressBar value={report.overall_readiness} />
            <p className="text-body-md text-light-on-surface">{report.executive_summary}</p>
            <div className="flex flex-wrap gap-gutter-xs">
              {report.sections.map((sec) => (
                <StatusBadge
                  key={sec.stage}
                  label={`${sec.stage}: ${sec.status}`}
                  variant={sec.status === 'complete' ? 'verified' : 'warning'}
                />
              ))}
            </div>
            <div className="pt-gutter-sm">
              <Link to={`/reports/${data?.session_id || 'latest'}`}>
                <Button variant="primary">Open Full Report</Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      ) : (
        <Card variant="elevated" padding="lg">
          <CardContent>
            <div className="text-center py-gutter-xl">
              <div className="w-20 h-20 mx-auto mb-gutter-md rounded-full bg-light-primary-container flex items-center justify-center">
                <span className="material-symbols-outlined text-[40px] text-light-primary">folder_open</span>
              </div>
              <h3 className="font-headline text-headline-sm text-light-on-surface">No Reports Generated Yet</h3>
              <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs max-w-md mx-auto">
                Generate a comprehensive career readiness report from your active session. Missing stages are transparently marked without fabrication.
              </p>
              <Button variant="primary" className="mt-gutter-md" onClick={handleGenerate} loading={isGenerating}>
                Generate Career Report
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
