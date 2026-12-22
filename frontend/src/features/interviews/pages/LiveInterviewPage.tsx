/**
 * Live Interview Room Page
 * Conducts an interactive, turn-by-turn adaptive interview with real-time rubric evaluation.
 */

import { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Badge } from '../../../components/common/Badge';
import { ProgressBar } from '../../../components/common/Progress';
import { useToast } from '../../../components/feedback/Toaster';
import { useSessionContext } from '../../../hooks/useSessionContext';
import { api } from '../../../services/api/client';
import type { AnswerEvaluation, InterviewQuestion, StartInterviewResponse } from '../../../types/api';

export function LiveInterviewPage() {
  const { interviewId } = useParams<{ interviewId: string }>();
  const location = useLocation();
  const navigate = useNavigate();
  const { sessionId } = useSessionContext();
  const { success: toastSuccess, error: toastError } = useToast();

  const initialStart = (location.state as { initialStart?: StartInterviewResponse } | null)?.initialStart;

  const [overrideQuestion, setOverrideQuestion] = useState<InterviewQuestion | null>(null);
  const [overrideAnswered, setOverrideAnswered] = useState<number | null>(null);
  const [overrideTotal, setOverrideTotal] = useState<number | null>(null);
  const [answer, setAnswer] = useState('');
  const [lastEvaluation, setLastEvaluation] = useState<AnswerEvaluation | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const { data: detail, isLoading } = useQuery({
    queryKey: ['interview', interviewId],
    queryFn: () => api.interviews.get(interviewId as string),
    enabled: Boolean(interviewId) && !initialStart,
  });

  useEffect(() => {
    if (detail?.status === 'completed') {
      navigate(`/interviews/${interviewId}/results`, { replace: true });
    }
  }, [detail?.status, interviewId, navigate]);

  const currentQuestion =
    overrideQuestion ?? initialStart?.question ?? detail?.questions[detail.questions.length - 1]?.payload ?? null;
  const answeredCount = overrideAnswered ?? initialStart?.progress.answered ?? detail?.evaluations.length ?? 0;
  const totalCount =
    overrideTotal ?? initialStart?.progress.total ?? detail?.session?.max_questions ?? Math.max(detail?.questions.length ?? 0, 8);

  const submitAnswer = async (endInterview: boolean) => {
    if (!interviewId) return;
    if (!endInterview && !answer.trim()) {
      toastError('Answer required', 'Please enter your response before submitting.');
      return;
    }
    setIsSubmitting(true);
    try {
      const res = await api.interviews.evaluateAnswer({
        session_id: initialStart?.session_id || detail?.session_id || sessionId,
        interview_id: interviewId,
        answer: answer.trim() || 'Candidate ended the interview early.',
        end_interview: endInterview,
      });
      setLastEvaluation(res.evaluation);
      setOverrideAnswered(res.progress.answered);
      setOverrideTotal(res.progress.total);
      setAnswer('');

      if (res.complete) {
        toastSuccess('Interview completed', `Overall score: ${Math.round(res.scorecard?.aggregate_score ?? res.evaluation.overall_score)}/100`);
        navigate(`/interviews/${interviewId}/results`, { state: { scorecard: res.scorecard } });
        return;
      }

      if (res.next_question) {
        setOverrideQuestion(res.next_question);
      }
      toastSuccess('Answer evaluated', `Score: ${Math.round(res.evaluation.overall_score)}/100`);
    } catch (err: unknown) {
      const msg = (err as { message?: string })?.message || 'Failed to evaluate answer.';
      toastError('Submission failed', msg);
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading && !currentQuestion) {
    return (
      <div className="w-full max-w-4xl mx-auto">
        <Card variant="elevated" padding="lg">
          <CardContent>
            <p className="text-body-md text-light-on-surface-variant">Loading interview room...</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="w-full max-w-4xl mx-auto space-y-gutter-lg">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-md">
        <div>
          <h1 className="font-headline text-headline-lg text-light-on-surface">Live Interview Room</h1>
          <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
            Session: {interviewId}
          </p>
        </div>
        <div className="flex gap-gutter-sm">
          <Button variant="secondary" size="sm" onClick={() => submitAnswer(true)} disabled={isSubmitting}>
            End &amp; Score Interview
          </Button>
          <Link to="/interviews">
            <Button variant="ghost" size="sm">Back to Studio</Button>
          </Link>
        </div>
      </div>

      <Card variant="elevated" padding="md">
        <CardContent>
          <div className="flex justify-between text-body-sm mb-1">
            <span>Progress</span>
            <span>{answeredCount} / {totalCount} answered</span>
          </div>
          <ProgressBar value={totalCount > 0 ? (answeredCount / totalCount) * 100 : 0} />
        </CardContent>
      </Card>

      {currentQuestion && (
        <Card variant="elevated" padding="lg">
          <CardHeader
            title={`Round: ${currentQuestion.round.replace(/_/g, ' ')}`}
            subtitle={currentQuestion.rationale}
            badge={<Badge variant="primary" className="uppercase">{currentQuestion.difficulty}</Badge>}
          />
          <CardContent className="space-y-gutter-lg">
            <div className="p-gutter-md rounded-lg bg-light-surface-variant/40 border border-light-outline-variant">
              <p className="font-headline text-title-md text-light-on-surface">{currentQuestion.question}</p>
            </div>

            {currentQuestion.evaluation_criteria.length > 0 && (
              <div>
                <p className="text-label-sm text-light-on-surface-variant mb-1">Expected Signals</p>
                <div className="flex flex-wrap gap-gutter-xs">
                  {currentQuestion.evaluation_criteria.map((c, i) => (
                    <Badge key={i} variant="secondary">{c}</Badge>
                  ))}
                </div>
              </div>
            )}

            <div>
              <label className="block text-label-md text-light-on-surface mb-gutter-sm">Your Answer</label>
              <textarea
                rows={7}
                value={answer}
                onChange={(e) => setAnswer(e.target.value)}
                className="w-full rounded border border-light-outline-variant bg-light-surface text-light-on-surface placeholder:text-light-outline px-gutter-md py-gutter-sm focus:outline-none focus:ring-1 focus:ring-light-primary focus:border-light-primary"
                placeholder="Write a structured answer (STAR for behavioral, trade-offs and metrics for technical/system design)..."
              />
            </div>

            <div className="flex flex-wrap gap-gutter-md">
              <Button variant="with-icon" size="lg" onClick={() => submitAnswer(false)} loading={isSubmitting}>
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">send</span>
                Submit Answer
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {lastEvaluation && (
        <Card variant="elevated" padding="lg">
          <CardHeader
            title="Previous Answer Feedback"
            badge={<Badge variant="primary">{Math.round(lastEvaluation.overall_score)}/100</Badge>}
          />
          <CardContent className="space-y-gutter-sm">
            {lastEvaluation.strengths.length > 0 && (
              <p className="text-body-sm text-light-on-surface">
                <strong>Strengths:</strong> {lastEvaluation.strengths.join('; ')}
              </p>
            )}
            {lastEvaluation.coaching.length > 0 && (
              <p className="text-body-sm text-light-on-surface-variant">
                <strong>Coaching:</strong> {lastEvaluation.coaching.join('; ')}
              </p>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
