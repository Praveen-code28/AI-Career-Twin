/**
 * Sign Up Page
 * Based on the CareerTwin AI Stitch design
 */

import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { clsx } from 'clsx';
import { useAuth } from '../../../hooks/useAuth';
import { useToast } from '../../../components/feedback/Toaster';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { Card, CardContent } from '../../../components/common/Card';

const signUpSchema = z.object({
  full_name: z.string().min(2, 'Name must be at least 2 characters').max(200, 'Name is too long'),
  email: z.string().email('Please enter a valid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  confirmPassword: z.string(),
}).refine((data) => data.password === data.confirmPassword, {
  message: 'Passwords do not match',
  path: ['confirmPassword'],
});

type SignUpFormData = z.infer<typeof signUpSchema>;

export function SignUpPage() {
  const navigate = useNavigate();
  const { register: registerUser } = useAuth();
  const { success: toastSuccess, error: toastError } = useToast();
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm<SignUpFormData>({
    resolver: zodResolver(signUpSchema),
    defaultValues: {
      full_name: '',
      email: '',
      password: '',
      confirmPassword: '',
    },
  });

  const password = watch('password');

  const getPasswordStrength = (pwd: string) => {
    let strength = 0;
    if (pwd.length >= 8) strength++;
    if (/[A-Z]/.test(pwd)) strength++;
    if (/[a-z]/.test(pwd)) strength++;
    if (/[0-9]/.test(pwd)) strength++;
    if (/[^A-Za-z0-9]/.test(pwd)) strength++;
    return strength;
  };

  const strength = getPasswordStrength(password);
  const strengthLabels = ['Very weak', 'Weak', 'Fair', 'Good', 'Strong'];
  const strengthColors = ['bg-light-error', 'bg-light-warning', 'bg-light-warning', 'bg-light-secondary', 'bg-light-success'];

  const onSubmit = async (data: SignUpFormData) => {
    setIsLoading(true);
    try {
      await registerUser(data.email, data.password, data.full_name);
      toastSuccess('Account created!', 'Welcome to CareerTwin AI. Let\'s build your career twin.');
      navigate('/onboarding/career-goals');
    } catch (error: unknown) {
      const err = error as { code?: string; message?: string };
      if (err.code === 'conflict') {
        toastError('Sign up failed', 'An account with that email already exists.');
      } else {
        toastError('Sign up failed', err.message || 'An unexpected error occurred. Please try again.');
      }
    } finally {
      setIsLoading(false);
    }
  };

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
          <h1 className="font-headline text-headline-lg text-light-on-surface">Create your account</h1>
          <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm">Start building your AI career twin today</p>
        </div>

        <Card variant="elevated" padding="lg">
          <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-gutter-base" noValidate>
            <Input
              {...register('full_name')}
              type="text"
              label="Full Name"
              placeholder="Ada Lovelace"
              error={errors.full_name?.message}
              autoComplete="name"
              autoFocus
            />

            <Input
              {...register('email')}
              type="email"
              label="Email"
              placeholder="you@example.com"
              error={errors.email?.message}
              autoComplete="email"
            />

            <div className="space-y-gutter-xs">
              <label htmlFor="signup-password" className="block text-label-md text-light-on-surface">Password</label>
              <div className="relative">
                <input
                  {...register('password')}
                  id="signup-password"
                  type="password"
                  placeholder="••••••••"
                  autoComplete="new-password"
                  className={clsx(
                    'w-full rounded border bg-light-surface text-light-on-surface placeholder:text-light-outline px-gutter-md py-gutter-sm pr-12',
                    'transition-state focus:outline-none focus:ring-1 focus:ring-light-primary focus:border-light-primary',
                    errors.password ? 'border-light-error focus:ring-light-error focus:border-light-error' : 'border-light-outline-variant'
                  )}
                  aria-invalid={errors.password ? 'true' : 'false'}
                  aria-describedby={errors.password ? 'password-error' : 'password-strength'}
                />
                <button
                  type="button"
                  className="absolute right-gutter-md top-1/2 -translate-y-1/2 text-light-outline hover:text-light-on-surface"
                  aria-label="Toggle password visibility"
                >
                  <span className="material-symbols-outlined text-[20px]" aria-hidden="true">visibility</span>
                </button>
              </div>
              {errors.password && (
                <p id="password-error" className="text-label-sm text-light-error" role="alert">{errors.password.message}</p>
              )}
              {!errors.password && password && (
                <div id="password-strength" className="flex items-center gap-gutter-sm">
                  <div className="flex-1 h-1.5 bg-light-surface-container rounded-full overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all duration-300"
                      style={{
                        width: `${(strength / 5) * 100}%`,
                        backgroundColor: strengthColors[strength - 1] || 'transparent',
                      }}
                    />
                  </div>
                  <span className="font-label text-label-sm text-light-on-surface-variant whitespace-nowrap">
                    {strengthLabels[strength - 1] || ''}
                  </span>
                </div>
              )}
            </div>

            <Input
              {...register('confirmPassword')}
              type="password"
              label="Confirm Password"
              placeholder="••••••••"
              error={errors.confirmPassword?.message}
              autoComplete="new-password"
              helperText={password && !errors.confirmPassword ? 'Passwords match' : undefined}
            />

            <div className="flex items-start gap-gutter-sm">
              <input
                type="checkbox"
                id="terms"
                required
                className="mt-1 w-4 h-4 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
              />
              <label htmlFor="terms" className="font-body text-body-sm text-light-on-surface-variant">
                I agree to the <a href="#" className="text-light-primary hover:underline">Terms of Service</a> and <a href="#" className="text-light-primary hover:underline">Privacy Policy</a>
              </label>
            </div>

            <Button type="submit" size="lg" loading={isLoading} className="w-full">
              Create account
            </Button>
          </form>

          <div className="relative my-gutter-base">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-light-outline-variant" />
            </div>
            <div className="relative flex justify-center text-light-outline">
              <span className="px-gutter-sm bg-light-surface font-label text-label-sm">Or continue with</span>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-gutter-md">
            <Button variant="outline" type="button" className="w-full">
              <svg className="w-5 h-5 mr-2" viewBox="0 0 24 24" aria-hidden="true">
                <path fill="currentColor" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" />
                <path fill="currentColor" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                <path fill="currentColor" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" />
                <path fill="currentColor" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
              </svg>
              Google
            </Button>
            <Button variant="outline" type="button" className="w-full">
              <svg className="w-5 h-5 mr-2" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">
                <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z" />
              </svg>
              GitHub
            </Button>
          </div>
        </Card>

        <p className="text-center font-body text-body-sm text-light-outline mt-gutter-lg">
          Already have an account? <Link to="/sign-in" className="text-light-primary hover:underline font-label">Sign in</Link>
        </p>
      </div>
    </div>
  );
}