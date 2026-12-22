/**
 * Interview Configuration Page
 */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { StatusBadge } from '../../../components/common/Badge';
import { useToast } from '../../../components/feedback/Toaster';
import { useSessionContext } from '../../../hooks/useSessionContext';
import { api } from '../../../services/api/client';

const interviewConfigSchema = z.object({
  role: z.string().min(2, 'Role is required'),
  company: z.string().optional(),
  interview_type: z.enum(['hr', 'technical', 'system_design', 'behavioral', 'hiring_manager', 'adversarial']),
  mode: z.enum(['quick', 'full_loop', 'custom']),
  difficulty: z.enum(['junior', 'mid', 'senior', 'staff']),
  max_questions: z.number().int().min(3).max(30),
  adversarial_enabled: z.boolean(),
  focus_areas: z.array(z.string()).optional(),
  allow_cloud: z.boolean(),
});

type InterviewConfigFormData = z.input<typeof interviewConfigSchema>;

const DEFAULT_VALUES: InterviewConfigFormData = {
  role: '',
  company: '',
  interview_type: 'technical',
  mode: 'quick',
  difficulty: 'mid',
  max_questions: 8,
  adversarial_enabled: true,
  focus_areas: [],
  allow_cloud: false,
};

export function InterviewConfigPage() {
  const navigate = useNavigate();
  const { sessionId, setSessionId, targetRole } = useSessionContext();
  const { success: toastSuccess, error: toastError } = useToast();
  const [isStarting, setIsStarting] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<InterviewConfigFormData>({
    resolver: zodResolver(interviewConfigSchema),
    defaultValues: {
      ...DEFAULT_VALUES,
      role: targetRole || '',
    },
  });

  const onSubmit = async (data: InterviewConfigFormData) => {
    setIsStarting(true);
    try {
      const res = await api.interviews.start({
        session_id: sessionId,
        role: data.role.trim(),
        company: data.company?.trim() || undefined,
        interview_type: data.interview_type,
        mode: data.mode,
        difficulty: data.difficulty,
        max_questions: data.max_questions,
        adversarial_enabled: data.adversarial_enabled,
        focus_areas: data.focus_areas?.length ? data.focus_areas : undefined,
        allow_cloud: data.allow_cloud,
      });
      setSessionId(res.session_id);
      toastSuccess('Interview started', `Round: ${res.question.round}`);
      navigate(`/interviews/${res.interview_id}`, { state: { initialStart: res } });
    } catch (err: unknown) {
      const msg = (err as { message?: string })?.message || 'Failed to start interview.';
      toastError('Start failed', msg);
    } finally {
      setIsStarting(false);
    }
  };

  return (
    <div className="w-full max-w-3xl mx-auto">
      <div className="mb-gutter-xl">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Configure Interview</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Set up your mock interview session</p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Interview Settings"
          subtitle="Choose the type, difficulty, and focus areas for your interview"
          badge={<StatusBadge label="Local Processing" variant="verified" />}
        />
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-gutter-lg">
            <Input
              {...register('role')}
              label="Target Role"
              placeholder="e.g., Senior ML Engineer"
              error={errors.role?.message}
            />

            <Input
              {...register('company')}
              label="Company (optional)"
              placeholder="e.g., Google, Stripe"
            />

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <div>
                <label className="block text-label-md text-light-on-surface mb-gutter-sm">Interview Type</label>
                <select {...register('interview_type')} className="w-full rounded border border-light-outline-variant bg-light-surface text-light-on-surface px-gutter-md py-gutter-sm focus:outline-none focus:ring-1 focus:ring-light-primary focus:border-light-primary">
                  <option value="hr">HR / Behavioral</option>
                  <option value="technical">Technical</option>
                  <option value="system_design">System Design</option>
                  <option value="behavioral">Behavioral</option>
                  <option value="hiring_manager">Hiring Manager</option>
                  <option value="adversarial">Adversarial</option>
                </select>
              </div>

              <div>
                <label className="block text-label-md text-light-on-surface mb-gutter-sm">Mode</label>
                <select {...register('mode')} className="w-full rounded border border-light-outline-variant bg-light-surface text-light-on-surface px-gutter-md py-gutter-sm focus:outline-none focus:ring-1 focus:ring-light-primary focus:border-light-primary">
                  <option value="quick">Quick (5-8 questions)</option>
                  <option value="full_loop">Full Loop (10-15 questions)</option>
                  <option value="custom">Custom</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <div>
                <label className="block text-label-md text-light-on-surface mb-gutter-sm">Difficulty</label>
                <select {...register('difficulty')} className="w-full rounded border border-light-outline-variant bg-light-surface text-light-on-surface px-gutter-md py-gutter-sm focus:outline-none focus:ring-1 focus:ring-light-primary focus:border-light-primary">
                  <option value="junior">Junior</option>
                  <option value="mid">Mid</option>
                  <option value="senior">Senior</option>
                  <option value="staff">Staff</option>
                </select>
              </div>

              <div>
                <label className="block text-label-md text-light-on-surface mb-gutter-sm">Max Questions</label>
                <Input
                  {...register('max_questions', { valueAsNumber: true })}
                  type="number"
                  min={3}
                  max={30}
                  error={errors.max_questions?.message}
                />
              </div>
            </div>

            <div className="flex items-center gap-gutter-sm">
              <input
                type="checkbox"
                id="adversarial"
                {...register('adversarial_enabled')}
                className="w-4 h-4 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
              />
              <label htmlFor="adversarial" className="font-body text-body-md text-light-on-surface">Enable adversarial questions</label>
            </div>

            <div>
              <label className="block text-label-md text-light-on-surface mb-gutter-sm">Focus Areas</label>
              <div className="flex flex-wrap gap-gutter-sm">
                {['Algorithms', 'System Design', 'ML Fundamentals', 'MLOps', 'Data Structures', 'Distributed Systems', 'Databases', 'Cloud Architecture'].map((area) => (
                  <label key={area} className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded border border-light-outline-variant text-light-on-surface-variant hover:border-light-primary cursor-pointer">
                    <input
                      type="checkbox"
                      value={area}
                      {...register('focus_areas')}
                      className="w-4 h-4 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
                    />
                    <span className="font-body text-body-sm">{area}</span>
                  </label>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-gutter-sm">
              <input
                type="checkbox"
                id="allow-cloud"
                {...register('allow_cloud')}
                className="w-4 h-4 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
              />
              <label htmlFor="allow-cloud" className="font-body text-body-md text-light-on-surface">
                Allow cloud processing for enhanced evaluation
              </label>
            </div>

            <Button type="submit" variant="with-icon" size="lg" className="w-full" loading={isStarting}>
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">play_arrow</span>
              Start Interview
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
