/**
 * Onboarding - Resume Import Page
 * Based on the CareerTwin AI Stitch design
 */

import { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { clsx } from 'clsx';
import { useAuth } from '../../../hooks/useAuth';
import { useToast } from '../../../components/feedback/Toaster';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { ProgressBar } from '../../../components/common/Progress';
import { Badge } from '../../../components/common/Badge';
import { api } from '../../../services/api/client';
import type { ResumeAnalysis } from '../../../types/api';

const resumeImportSchema = z.object({
  target_role: z.string().min(2, 'Target role is required for analysis'),
  allow_cloud: z.boolean().default(false),
});

type ResumeImportFormData = z.input<typeof resumeImportSchema>;

const ALLOWED_TYPES = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'text/plain', 'text/markdown'];
const MAX_FILE_SIZE = 8 * 1024 * 1024; // 8MB

export function ResumeImportPage() {
  const navigate = useNavigate();
  const { user, refreshUser } = useAuth();
  const { success: toastSuccess, error: toastError } = useToast();
  const [isLoading, setIsLoading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadStage, setUploadStage] = useState<'idle' | 'uploading' | 'processing' | 'complete' | 'error'>('idle');
  const [analysisResult, setAnalysisResult] = useState<ResumeAnalysis | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<ResumeImportFormData>({
    resolver: zodResolver(resumeImportSchema),
    defaultValues: {
      target_role: '',
      allow_cloud: false,
    },
  });

  const targetRole = watch('target_role');
  const allowCloud = watch('allow_cloud');

  const validateFile = useCallback((file: File): string | null => {
    if (!ALLOWED_TYPES.includes(file.type)) {
      return 'Only PDF, DOCX, TXT, and Markdown files are supported.';
    }
    if (file.size > MAX_FILE_SIZE) {
      return `File size must be less than ${MAX_FILE_SIZE / (1024 * 1024)} MB.`;
    }
    return null;
  }, []);

  const handleFileChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const validationError = validateFile(file);
    if (validationError) {
      setError(validationError);
      toastError('Invalid file', validationError);
      return;
    }

    setError(null);
    uploadFile(file);
  }, [validateFile, toastError]);

  const uploadFile = async (file: File) => {
    setIsLoading(true);
    setUploadStage('uploading');
    setUploadProgress(0);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('target_role', targetRole);
      formData.append('allow_cloud', String(allowCloud));

      // Simulate upload progress
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => Math.min(prev + 10, 90));
      }, 200);

      const response = await api.resume.upload(file, {
        target_role: targetRole,
        allow_cloud: allowCloud,
      });

      clearInterval(progressInterval);
      setUploadProgress(100);
      setUploadStage('processing');

      // Simulate processing
      await new Promise(resolve => setTimeout(resolve, 1000));

      setAnalysisResult(response.analysis);
      setUploadStage('complete');
      toastSuccess('Resume analyzed!', 'Your resume has been processed successfully.');

      // Auto-advance after a delay
      setTimeout(() => {
        navigate('/onboarding/profile-review');
      }, 2000);
    } catch (err: unknown) {
      const error = err as { message?: string; code?: string };
      setUploadStage('error');
      setError(error.message || 'Failed to upload and analyze resume.');
      toastError('Upload failed', error.message || 'Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSkip = () => {
    navigate('/onboarding/profile-review');
  };

  return (
    <div className="w-full max-w-3xl mx-auto">
      {/* Progress Header */}
      <div className="mb-gutter-xl">
        <div className="flex items-center justify-between mb-gutter-sm">
          <h1 className="font-headline text-headline-md text-light-on-surface">Resume Import</h1>
        </div>
        <p className="font-body text-body-md text-light-on-surface-variant">
          Upload your resume to automatically extract your profile and run an ATS analysis.
        </p>
      </div>

      <Card variant="elevated" padding="lg">
        <form onSubmit={(e) => e.preventDefault()} noValidate>
          <Input
            {...register('target_role')}
            label="Target Role (for analysis)"
            placeholder="e.g., Senior Backend Engineer, ML Engineer"
            error={errors.target_role?.message}
            autoComplete="off"
          />

          {/* Cloud Consent */}
          <div className="mt-gutter-base p-gutter-base rounded-lg bg-light-surface-container-low border border-light-outline-variant">
            <div className="flex items-start gap-gutter-sm">
              <input
                type="checkbox"
                id="allow-cloud"
                {...register('allow_cloud')}
                className="mt-1 w-4 h-4 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
              />
              <div>
                <label htmlFor="allow-cloud" className="font-title text-title-sm text-light-on-surface">
                  Allow cloud processing for enhanced analysis
                </label>
                <p className="font-body text-body-sm text-light-on-surface-variant mt-gutter-xs">
                  Uses Adaption cloud AI for deeper insights. Your data is redacted before sending to the cloud.
                  <a href="/settings/privacy" className="text-light-primary hover:underline ml-gutter-xs">Learn more</a>
                </p>
              </div>
            </div>
          </div>

          {/* File Upload Area */}
          <div className="mt-gutter-lg">
            <label className="block text-label-md text-light-on-surface mb-gutter-sm">Upload Resume</label>
            <div
              className={clsx(
                'relative border-2 border-dashed rounded-lg p-gutter-xl text-center transition-colors',
                uploadStage === 'uploading' || uploadStage === 'processing'
                  ? 'border-light-primary bg-light-primary-container/10'
                  : 'border-light-outline-variant hover:border-light-primary hover:bg-light-surface-container-low'
              )}
            >
              <input
                type="file"
                id="resume-file"
                accept=".pdf,.docx,.txt,.md"
                onChange={handleFileChange}
                className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                disabled={isLoading}
                aria-label="Upload resume file"
              />
              <div className="relative">
                {uploadStage === 'idle' && (
                  <>
                    <span className="material-symbols-outlined text-[48px] text-light-outline block mb-gutter-sm">cloud_upload</span>
                    <p className="font-body text-body-lg text-light-on-surface">Drag & drop your resume here</p>
                    <p className="font-body text-body-sm text-light-outline mt-gutter-xs">or click to browse</p>
                    <p className="font-body text-body-sm text-light-outline mt-gutter-md">PDF, DOCX, TXT, MD · Up to 8 MB</p>
                  </>
                )}
                {uploadStage === 'uploading' && (
                  <>
                    <span className="material-symbols-outlined text-[48px] text-light-primary block mb-gutter-sm animate-spin">cloud_upload</span>
                    <p className="font-body text-body-lg text-light-on-surface">Uploading...</p>
                    <ProgressBar value={uploadProgress} max={100} size="md" showValue={true} variant="primary" />
                  </>
                )}
                {uploadStage === 'processing' && (
                  <>
                    <span className="material-symbols-outlined text-[48px] text-light-primary block mb-gutter-sm animate-pulse">psychology</span>
                    <p className="font-body text-body-lg text-light-on-surface">Analyzing with AI...</p>
                    <div className="h-2 bg-light-surface-container rounded-full overflow-hidden mt-gutter-md">
                      <div className="h-full bg-light-primary rounded-full animate-pulse" style={{ width: '100%' }} />
                    </div>
                  </>
                )}
                {uploadStage === 'complete' && (
                  <>
                    <span className="material-symbols-outlined text-[48px] text-light-success block mb-gutter-sm">check_circle</span>
                    <p className="font-body text-body-lg text-light-on-surface">Analysis complete!</p>
                    <p className="font-body text-body-sm text-light-outline mt-gutter-xs">Redirecting to review...</p>
                  </>
                )}
                {uploadStage === 'error' && (
                  <>
                    <span className="material-symbols-outlined text-[48px] text-light-error block mb-gutter-sm">error</span>
                    <p className="font-body text-body-lg text-light-on-surface">Upload failed</p>
                    {error && <p className="font-body text-body-sm text-light-error mt-gutter-xs">{error}</p>}
                    <Button variant="secondary" size="sm" className="mt-gutter-md" onClick={() => setUploadStage('idle')}>
                      Try again
                    </Button>
                  </>
                )}
              </div>
            </div>
          </div>

          {/* Analysis Preview */}
          {analysisResult && (
            <div className="mt-gutter-lg p-gutter-base rounded-lg bg-light-success-container border border-light-success">
              <div className="flex items-center gap-gutter-sm mb-gutter-sm">
                <span className="material-symbols-outlined text-light-success">preview</span>
                <span className="font-title text-title-sm text-light-on-success-container">Analysis Preview</span>
              </div>
              <div className="grid grid-cols-3 gap-gutter-md text-center">
                <div>
                  <p className="font-headline text-headline-md text-light-on-success-container">
                    {(analysisResult as { ats?: { overall: number } }).ats?.overall || 0}%
                  </p>
                  <p className="font-label text-label-sm text-light-on-success-container/80">ATS Score</p>
                </div>
                <div>
                  <p className="font-headline text-headline-md text-light-on-success-container">
                    {(analysisResult as { skills?: { total: number } }).skills?.total || 0}
                  </p>
                  <p className="font-label text-label-sm text-light-on-success-container/80">Skills Found</p>
                </div>
                <div>
                  <p className="font-headline text-headline-md text-light-on-success-container">
                    {(analysisResult as { resume?: { experience: unknown[] } }).resume?.experience?.length || 0}
                  </p>
                  <p className="font-label text-label-sm text-light-on-success-container/80">Experiences</p>
                </div>
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex flex-col sm:flex-row gap-gutter-md pt-gutter-lg border-t border-light-outline-variant mt-gutter-lg">
            <Button type="submit" variant="with-icon" size="lg" loading={isLoading} disabled={uploadStage !== 'idle' && uploadStage !== 'error'} className="w-full sm:w-auto">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">upload_file</span>
              {uploadStage === 'idle' ? 'Upload & Analyze' : 'Uploading...'}
            </Button>
            <Button type="button" variant="secondary" size="lg" onClick={handleSkip} className="w-full sm:w-auto">
              Skip for now
            </Button>
          </div>
        </form>
      </Card>

      <div className="mt-gutter-lg p-gutter-base rounded-lg bg-light-surface-container-low border border-light-outline-variant">
        <div className="flex items-start gap-gutter-sm">
          <span className="material-symbols-outlined text-light-primary mt-0.5 shrink-0">info</span>
          <div>
            <p className="font-title text-title-sm text-light-on-surface">Privacy first</p>
            <p className="font-body text-body-sm text-light-on-surface-variant mt-gutter-xs">
              Your resume is processed locally by default. Cloud processing only occurs with your explicit consent.
              You can delete your data at any time from <a href="/settings/privacy" className="text-light-primary hover:underline">Privacy Settings</a>.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}