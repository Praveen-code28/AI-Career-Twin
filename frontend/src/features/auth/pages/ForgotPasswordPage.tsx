/**
 * Forgot Password Page
 * Based on the CareerTwin AI Stitch design
 */

import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useToast } from '../../../components/feedback/Toaster';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { Card } from '../../../components/common/Card';

const forgotPasswordSchema = z.object({
  email: z.string().email('Please enter a valid email address'),
});

type ForgotPasswordFormData = z.infer<typeof forgotPasswordSchema>;

export function ForgotPasswordPage() {
  const { success: toastSuccess, error: toastError } = useToast();
  const [isLoading, setIsLoading] = useState(false);
  const [isSent, setIsSent] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ForgotPasswordFormData>({
    resolver: zodResolver(forgotPasswordSchema),
    defaultValues: {
      email: '',
    },
  });

  const onSubmit = async (_data: ForgotPasswordFormData) => {
    setIsLoading(true);
    try {
      // TODO: Call actual forgot password API
      // await api.auth.forgotPassword(data.email);

      // Simulate API call
      await new Promise(resolve => setTimeout(resolve, 1000));

      setIsSent(true);
      toastSuccess('Email sent!', 'If an account exists with that email, you will receive password reset instructions.');
    } catch (error: unknown) {
      const err = error as { message?: string };
      toastError('Failed to send email', err.message || 'Please try again later.');
    } finally {
      setIsLoading(false);
    }
  };

  if (isSent) {
    return (
      <div className="min-h-screen flex items-center justify-center p-gutter-base lg:p-gutter-lg">
        <div className="w-full max-w-md text-center">
          <div className="w-16 h-16 mx-auto mb-gutter-lg rounded-full bg-light-success-container flex items-center justify-center">
            <span className="material-symbols-outlined text-[32px] text-light-success">mark_email_read</span>
          </div>
          <h1 className="font-headline text-headline-lg text-light-on-surface">Check your email</h1>
          <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm">
            We've sent password reset instructions to your email address.
            Please check your inbox and follow the link to reset your password.
          </p>
          <div className="mt-gutter-lg flex flex-col gap-gutter-md">
            <Link to="/sign-in">
              <Button variant="secondary" size="lg" className="w-full">Back to sign in</Button>
            </Link>
            <Button variant="outline" size="lg" className="w-full" onClick={() => setIsSent(false)}>
              Resend email
            </Button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-gutter-base lg:p-gutter-lg">
      <div className="w-full max-w-md">
        <div className="text-center mb-gutter-xl">
          <Link to="/" className="inline-flex items-center gap-gutter-sm mb-gutter-lg">
            <div className="w-7 h-7 rounded bg-light-primary text-light-on-primary flex items-center justify-center shrink-0">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                <rect x="2" y="2" width="5" height="12" rx="1.5" stroke="currentColor" strokeWidth="1.5" />
                <rect x="9" y="2" width="5" height="12" rx="1.5" stroke="currentColor" strokeWidth="1.5" strokeOpacity="0.6" />
              </svg>
            </div>
            <span className="font-title text-title-md text-light-on-surface">CareerTwin AI</span>
          </Link>
          <h1 className="font-headline text-headline-lg text-light-on-surface">Forgot password?</h1>
          <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm">Enter your email and we'll send you reset instructions</p>
        </div>

        <Card variant="elevated" padding="lg">
          <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-gutter-base" noValidate>
            <Input
              {...register('email')}
              type="email"
              label="Email"
              placeholder="you@example.com"
              error={errors.email?.message}
              autoComplete="email"
              autoFocus
            />

            <Button type="submit" size="lg" loading={isLoading} className="w-full">
              Send reset link
            </Button>
          </form>

          <p className="text-center font-body text-body-sm text-light-outline mt-gutter-lg">
            Remember your password? <Link to="/sign-in" className="text-light-primary hover:underline font-label">Sign in</Link>
          </p>
        </Card>
      </div>
    </div>
  );
}