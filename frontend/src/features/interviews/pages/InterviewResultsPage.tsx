/**
 * Interview Results Page
 * Displays overall scorecard, per-question evaluations, and coaching feedback.
 */

import { Link, useLocation, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Badge } from '../../../components/common/Badge';
import { ProgressBar } from '../../../components/common/Progress';
import { api } from '../../../services/api/client';
import type { Scorecard } from '../../../types/api';

export function InterviewResultsPage() {
  const { interviewId } = useParams<{ interviewId: string }>();
  const location = useLocation();
  const stateScorecard = (location.state as { scorecard?: Scorecard } | null)?.scorecard;

  const { data: detail, isLoading, error } = useQuery({
    queryKey: ['interview', interviewId],
    queryFn: () => api.interviews.get(interviewId as string),
    enabled: Boolean(interviewId),
  });

  const avgScore = detail?.evaluations.length
    ? detail.evaluations.reduce((sum, item) => sum + item.score, 0) / detail.evaluations.length
    : stateScorecard?.aggregate_score ?? 0;

  return (
    <div className="w-full max-w-4xl mx-auto space-y-gutter-lg">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-md">
        <div>
          <h1 className="font-headline text-headline-lg text-light-on-surface">Interview Results</h1>
          <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
            {detail?.role ? `${detail.role} • ` : ''}Session: {interviewId}
          </p>
        </div>
        <div className="flex gap-gutter-sm">
          <Link to="/interviews/configure">
            <Button variant="secondary" size="sm">New Interview</Button>
          </Link>
          <Link to="/reports">
            <Button variant="primary" size="sm">Generate Career Report</Button>
          </Link>
        </div>
      </div>

      {isLoading ? (
        <Card variant="elevated" padding="lg">
          <CardContent>
            <p className="text-body-md text-light-on-surface-variant">Loading interview scorecard...</p>
          </CardContent>
        </Card>
      ) : error ? (
        <Card variant="elevated" padding="lg">
          <CardContent>
            <p className="text-body-md text-light-error">Unable to load interview results.</p>
          </CardContent>
        </Card>
      ) : (
        <>
          <Card variant="elevated" padding="lg">
            <CardHeader
              title="Overall Performance"
              subtitle={stateScorecard?.summary || `${detail?.evaluations.length ?? 0} evaluated answer(s)`}
              badge={
                <Badge variant="primary">
                  {Math.round(avgScore)}/100
                </Badge>
              }
            />
            <CardContent className="space-y-gutter-md">
              <ProgressBar value={avgScore} />
              {stateScorecard && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-md pt-gutter-sm">
                  <div>
                    <h4 className="font-headline text-title-sm text-light-on-surface mb-1">Strengths</h4>
                    <ul className="list-disc pl-5 text-body-sm text-light-on-surface-variant space-y-1">
                      {stateScorecard.strengths.map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>
                  <div>
                    <h4 className="font-headline text-title-sm text-light-on-surface mb-1">Areas to Improve</h4>
                    <ul className="list-disc pl-5 text-body-sm text-light-on-surface-variant space-y-1">
                      {stateScorecard.concerns.map((c, i) => <li key={i}>{c}</li>)}
                    </ul>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {detail?.questions.map((q, idx) => {
            const ev = detail.evaluations[idx];
            return (
              <Card key={q.ordinal} variant="elevated" padding="lg">
                <CardHeader
                  title={`Question ${q.ordinal}`}
                  subtitle={q.payload?.round ? `Round: ${q.payload.round}` : undefined}
                  badge={ev ? <Badge variant="secondary">{Math.round(ev.score)}/100</Badge> : undefined}
                />
                <CardContent className="space-y-gutter-sm">
                  <p className="font-body text-body-md text-light-on-surface">{q.question}</p>
                  {ev?.payload?.strengths && ev.payload.strengths.length > 0 && (
                    <p className="text-body-sm text-light-on-surface-variant">
                      <strong>Strengths:</strong> {ev.payload.strengths.join('; ')}
                    </p>
                  )}
                  {ev?.payload?.coaching && ev.payload.coaching.length > 0 && (
                    <p className="text-body-sm text-light-on-surface-variant">
                      <strong>Coaching:</strong> {ev.payload.coaching.join('; ')}
                    </p>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </>
      )}
    </div>
  );
}
