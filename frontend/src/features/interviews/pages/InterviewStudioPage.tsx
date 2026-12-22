/**
 * Interview Studio Page
 * Lists past mock interview sessions and launches new adaptive interviews.
 */

import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Badge, StatusBadge } from '../../../components/common/Badge';
import { api } from '../../../services/api/client';

export function InterviewStudioPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ['interviews'],
    queryFn: () => api.interviews.list(),
  });

  const interviews = data?.interviews ?? [];

  return (
    <div className="w-full max-w-5xl mx-auto space-y-gutter-lg">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-md">
        <div>
          <h1 className="font-headline text-headline-lg text-light-on-surface">Interview Studio</h1>
          <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
            Practice adaptive multi-round interviews with six specialist personas and six-dimension rubric grading.
          </p>
        </div>
        <Link to="/interviews/configure">
          <Button variant="with-icon">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">play_arrow</span>
            Start New Interview
          </Button>
        </Link>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Interview History"
          subtitle="Resume an active interview or review completed scorecards"
          badge={<StatusBadge label={`${interviews.length} Sessions`} variant="verified" />}
        />
        <CardContent>
          {isLoading ? (
            <p className="text-body-md text-light-on-surface-variant">Loading interview sessions...</p>
          ) : error ? (
            <p className="text-body-md text-light-error">Unable to load interview history.</p>
          ) : interviews.length === 0 ? (
            <div className="text-center py-gutter-xl">
              <div className="w-20 h-20 mx-auto mb-gutter-md rounded-full bg-light-primary-container flex items-center justify-center">
                <span className="material-symbols-outlined text-[40px] text-light-primary">record_voice_over</span>
              </div>
              <h3 className="font-headline text-headline-sm text-light-on-surface">No Interviews Yet</h3>
              <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs max-w-md mx-auto">
                Configure your first mock interview across HR, Technical, System Design, Behavioral, or Hiring Manager rounds.
              </p>
              <Link to="/interviews/configure">
                <Button variant="primary" className="mt-gutter-md">Configure Interview</Button>
              </Link>
            </div>
          ) : (
            <div className="space-y-gutter-sm">
              {interviews.map((item) => (
                <div
                  key={item.interview_id}
                  className="flex flex-col sm:flex-row sm:items-center justify-between gap-gutter-md p-gutter-md rounded border border-light-outline-variant"
                >
                  <div>
                    <div className="flex flex-wrap items-center gap-gutter-sm">
                      <span className="font-headline text-title-sm text-light-on-surface">
                        {item.role || 'Mock Interview'}
                      </span>
                      {item.interview_type && <Badge variant="secondary">{item.interview_type}</Badge>}
                      <Badge variant={item.status === 'completed' ? 'success' : 'primary'}>
                        {item.status}
                      </Badge>
                    </div>
                    <p className="text-body-sm text-light-on-surface-variant mt-1">
                      ID: {item.interview_id} • {new Date(item.created_at).toLocaleString()}
                    </p>
                  </div>
                  <div className="flex gap-gutter-sm">
                    {item.status === 'completed' ? (
                      <Link to={`/interviews/${item.interview_id}/results`}>
                        <Button variant="primary" size="sm">View Results</Button>
                      </Link>
                    ) : (
                      <Link to={`/interviews/${item.interview_id}`}>
                        <Button variant="primary" size="sm">Resume</Button>
                      </Link>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
