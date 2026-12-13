/**
 * Onboarding - Career Goals Page
 * Based on the CareerTwin AI Stitch design
 */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { clsx } from 'clsx';
import { useAuth } from '../../../hooks/useAuth';
import { useToast } from '../../../components/feedback/Toaster';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { Card, CardContent } from '../../../components/common/Card';
import { ProgressBar } from '../../../components/common/Progress';

const careerGoalsSchema = z.object({
  target_role: z.string().min(2, 'Please enter your target role'),
  target_industry: z.string().optional(),
  experience_level: z.enum(['student', 'entry', 'junior', 'mid', 'senior', 'staff', 'principal']),
  years_experience: z.number().min(0).max(60).optional(),
  career_interests: z.array(z.string()).optional(),
  preferred_work_type: z.enum(['full-time', 'contract', 'freelance', 'internship', 'open']).optional(),
  location_preference: z.string().optional(),
  remote_preference: z.enum(['remote', 'hybrid', 'onsite', 'flexible']).optional(),
  salary_expectation_min: z.number().optional(),
  salary_expectation_max: z.number().optional(),
});

type CareerGoalsFormData = z.infer<typeof careerGoalsSchema>;

const EXPERIENCE_LEVELS = [
  { value: 'student', label: 'Student', description: 'Currently studying' },
  { value: 'entry', label: 'Entry Level (0-1 years)', description: 'Just starting out' },
  { value: 'junior', label: 'Junior (1-3 years)', description: 'Early career' },
  { value: 'mid', label: 'Mid Level (3-6 years)', description: 'Experienced professional' },
  { value: 'senior', label: 'Senior (6-10 years)', description: 'Senior contributor' },
  { value: 'staff', label: 'Staff/Principal (10+ years)', description: 'Technical leader' },
];

const WORK_TYPES = [
  { value: 'full-time', label: 'Full-time', icon: 'work' },
  { value: 'contract', label: 'Contract', icon: 'assignment' },
  { value: 'freelance', label: 'Freelance', icon: 'laptop_mac' },
  { value: 'internship', label: 'Internship', icon: 'school' },
  { value: 'open', label: 'Open to opportunities', icon: 'explore' },
];

const REMOTE_PREFERENCES = [
  { value: 'remote', label: 'Fully Remote', icon: 'home' },
  { value: 'hybrid', label: 'Hybrid', icon: 'hybrid' },
  { value: 'onsite', label: 'On-site', icon: 'business' },
  { value: 'flexible', label: 'Flexible', icon: 'schedule' },
];

export function CareerGoalsPage() {
  const navigate = useNavigate();
  const { user, refreshUser } = useAuth();
  const { success: toastSuccess, error: toastError } = useToast();
  const [isLoading, setIsLoading] = useState(false);
  const [currentStep, setCurrentStep] = useState(1);
  const totalSteps = 4;

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<CareerGoalsFormData>({
    resolver: zodResolver(careerGoalsSchema),
    defaultValues: {
      target_role: '',
      target_industry: '',
      experience_level: 'junior',
      years_experience: undefined,
      career_interests: [],
      preferred_work_type: 'full-time',
      location_preference: '',
      remote_preference: 'flexible',
      salary_expectation_min: undefined,
      salary_expectation_max: undefined,
    },
  });

  const targetRole = watch('target_role');
  const experienceLevel = watch('experience_level');

  // Update years_experience based on experience_level
  const handleExperienceChange = (value: string) => {
    setValue('experience_level', value as CareerGoalsFormData['experience_level']);
    const yearsMap: Record<string, number> = {
      student: 0,
      entry: 0.5,
      junior: 2,
      mid: 4.5,
      senior: 8,
      staff: 12,
    };
    setValue('years_experience', yearsMap[value]);
  };

  const onSubmit = async (data: CareerGoalsFormData) => {
    setIsLoading(true);
    try {
      // Update user profile with career goals
      await fetch('/api/v1/profile', {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('careertwin_access_token')}`,
        },
        body: JSON.stringify({
          target_role: data.target_role,
          years_experience: data.years_experience,
          preferences: {
            target_industry: data.target_industry,
            experience_level: data.experience_level,
            career_interests: data.career_interests,
            preferred_work_type: data.preferred_work_type,
            location_preference: data.location_preference,
            remote_preference: data.remote_preference,
            salary_expectation_min: data.salary_expectation_min,
            salary_expectation_max: data.salary_expectation_max,
          },
        }),
      });

      await refreshUser();
      toastSuccess('Career goals saved!', 'Let\'s continue building your profile.');
      navigate('/onboarding/professional-profile');
    } catch (error: unknown) {
      const err = error as { message?: string };
      toastError('Failed to save', err.message || 'Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const renderStep1 = () => (
    <div className="flex flex-col gap-gutter-lg">
      <div>
        <label className="block text-label-md text-light-on-surface mb-gutter-sm">What is your target role?</label>
        <Input
          {...register('target_role')}
          type="text"
          placeholder="e.g., Senior Backend Engineer, ML Engineer, Product Manager"
          error={errors.target_role?.message}
          autoComplete="off"
        />
      </div>

      <div>
        <label className="block text-label-md text-light-on-surface mb-gutter-sm">Target industry (optional)</label>
        <Input
          {...register('target_industry')}
          type="text"
          placeholder="e.g., Fintech, Healthtech, E-commerce, AI/ML"
          autoComplete="off"
        />
      </div>

      <div>
        <label className="block text-label-md text-light-on-surface mb-gutter-sm">Experience level</label>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-gutter-md">
          {EXPERIENCE_LEVELS.map((level) => (
            <button
              key={level.value}
              type="button"
              onClick={() => handleExperienceChange(level.value)}
              className={clsx(
                'p-gutter-md rounded-lg border text-left transition-state',
                experienceLevel === level.value
                  ? 'border-light-primary bg-light-primary-container text-light-on-primary-container'
                  : 'border-light-outline-variant hover:border-light-primary hover:bg-light-surface-container-low'
              )}
            >
              <p className="font-title text-title-sm">{level.label}</p>
              <p className="font-body text-body-sm mt-gutter-xs opacity-80">{level.description}</p>
            </button>
          ))}
        </div>
      </div>
    </div>
  );

  const renderStep2 = () => (
    <div className="flex flex-col gap-gutter-lg">
      <div>
        <label className="block text-label-md text-light-on-surface mb-gutter-sm">Preferred work type</label>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-gutter-md">
          {WORK_TYPES.map((type) => (
            <button
              key={type.value}
              type="button"
              onClick={() => setValue('preferred_work_type', type.value as CareerGoalsFormData['preferred_work_type'])}
              className={clsx(
                'flex flex-col items-center gap-gutter-sm p-gutter-md rounded-lg border transition-state',
                watch('preferred_work_type') === type.value
                  ? 'border-light-primary bg-light-primary-container text-light-on-primary-container'
                  : 'border-light-outline-variant hover:border-light-primary hover:bg-light-surface-container-low'
              )}
            >
              <span className="material-symbols-outlined text-[24px]" aria-hidden="true">{type.icon}</span>
              <span className="font-label text-label-md">{type.label}</span>
            </button>
          ))}
        </div>
      </div>

      <div>
        <label className="block text-label-md text-light-on-surface mb-gutter-sm">Remote preference</label>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-gutter-md">
          {REMOTE_PREFERENCES.map((pref) => (
            <button
              key={pref.value}
              type="button"
              onClick={() => setValue('remote_preference', pref.value as CareerGoalsFormData['remote_preference'])}
              className={clsx(
                'flex flex-col items-center gap-gutter-sm p-gutter-md rounded-lg border transition-state',
                watch('remote_preference') === pref.value
                  ? 'border-light-primary bg-light-primary-container text-light-on-primary-container'
                  : 'border-light-outline-variant hover:border-light-primary hover:bg-light-surface-container-low'
              )}
            >
              <span className="material-symbols-outlined text-[24px]" aria-hidden="true">{pref.icon}</span>
              <span className="font-label text-label-md">{pref.label}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );

  const renderStep3 = () => (
    <div className="flex flex-col gap-gutter-lg">
      <div>
        <label className="block text-label-md text-light-on-surface mb-gutter-sm">Location preference (optional)</label>
        <Input
          {...register('location_preference')}
          type="text"
          placeholder="e.g., San Francisco Bay Area, Remote - US, London, UK"
          autoComplete="off"
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
        <div>
          <label className="block text-label-md text-light-on-surface mb-gutter-sm">Minimum salary expectation (optional)</label>
          <Input
            {...register('salary_expectation_min', { valueAsNumber: true })}
            type="number"
            placeholder="e.g., 120000"
            min="0"
            step="1000"
            inputMode="numeric"
          />
        </div>
        <div>
          <label className="block text-label-md text-light-on-surface mb-gutter-sm">Maximum salary expectation (optional)</label>
          <Input
            {...register('salary_expectation_max', { valueAsNumber: true })}
            type="number"
            placeholder="e.g., 180000"
            min="0"
            step="1000"
            inputMode="numeric"
          />
        </div>
      </div>
    </div>
  );

  const renderStep4 = () => (
    <div className="flex flex-col gap-gutter-lg">
      <p className="font-body text-body-md text-light-on-surface-variant">
        What areas interest you most? Select all that apply (optional).
      </p>
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-gutter-md">
        {[
          'Backend Engineering', 'Frontend Engineering', 'Full Stack', 'Machine Learning',
          'Data Engineering', 'DevOps/Platform', 'Mobile Development', 'System Design',
          'Security', 'Product Management', 'Technical Leadership', 'Open Source'
        ].map((interest) => {
          const currentInterests = watch('career_interests') ?? [];
          return (
            <label
              key={interest}
              className={clsx(
                'flex items-center gap-gutter-sm p-gutter-md rounded-lg border cursor-pointer transition-state',
                currentInterests.includes(interest)
                  ? 'border-light-primary bg-light-primary-container text-light-on-primary-container'
                  : 'border-light-outline-variant hover:border-light-primary hover:bg-light-surface-container-low'
              )}
            >
              <input
                type="checkbox"
                value={interest}
                checked={currentInterests.includes(interest)}
                onChange={(e) => {
                  if (e.target.checked) {
                    setValue('career_interests', [...currentInterests, interest]);
                  } else {
                    setValue('career_interests', currentInterests.filter((i) => i !== interest));
                  }
                }}
                className="w-4 h-4 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
              />
              <span className="font-body text-body-sm">{interest}</span>
            </label>
          );
        })}
      </div>
    </div>
  );

  const steps = [
    { label: 'Target Role', render: renderStep1 },
    { label: 'Work Preferences', render: renderStep2 },
    { label: 'Location & Salary', render: renderStep3 },
    { label: 'Interests', render: renderStep4 },
  ];

  return (
    <div className="w-full max-w-3xl mx-auto">
      {/* Progress Header */}
      <div className="mb-gutter-xl">
        <div className="flex items-center justify-between mb-gutter-sm">
          <h1 className="font-headline text-headline-md text-light-on-surface">Career Goals</h1>
          <span className="font-mono text-mono-sm text-light-outline tabular-nums">{currentStep} / {totalSteps}</span>
        </div>
        <ProgressBar value={currentStep} max={totalSteps} size="md" showValue={false} />
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm">
          Tell us about your career aspirations so we can tailor your Career Twin.
        </p>
      </div>

      <Card variant="elevated" padding="lg">
        <form onSubmit={handleSubmit(onSubmit)} noValidate>
          <div className="min-h-[300px]">
            {steps[currentStep - 1].render()}
          </div>

          {/* Navigation */}
          <div className="flex items-center justify-between pt-gutter-lg border-t border-light-outline-variant mt-gutter-lg">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setCurrentStep((prev) => Math.max(1, prev - 1))}
              disabled={currentStep === 1}
            >
              <span className="material-symbols-outlined text-[18px] mr-gutter-sm" aria-hidden="true">chevron_left</span>
              Back
            </Button>

            <div className="flex items-center gap-gutter-sm">
              {currentStep < totalSteps ? (
                <Button type="button" onClick={() => setCurrentStep((prev) => Math.min(totalSteps, prev + 1))}>
                  Next
                  <span className="material-symbols-outlined text-[18px] ml-gutter-sm" aria-hidden="true">chevron_right</span>
                </Button>
              ) : (
                <Button type="submit" loading={isLoading} className="w-full sm:w-auto">
                  <span className="material-symbols-outlined text-[18px] mr-gutter-sm" aria-hidden="true">check</span>
                  Complete Setup
                </Button>
              )}
            </div>
          </div>
        </form>
      </Card>

      <p className="text-center font-body text-body-sm text-light-outline mt-gutter-lg">
        You can always update these preferences later in <a href="/settings" className="text-light-primary hover:underline">Settings</a>.
      </p>
    </div>
  );
}