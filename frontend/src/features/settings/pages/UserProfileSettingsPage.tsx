/**
 * User Profile Settings Page
 */

import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { useToast } from '../../../components/feedback/Toaster';
import { useAuth } from '../../../hooks/useAuth';
import { api } from '../../../services/api/client';

const profileSettingsSchema = z.object({
  headline: z.string().max(240).optional(),
  location: z.string().max(160).optional(),
  target_role: z.string().max(160).optional(),
  years_experience: z.number().min(0).max(60).optional(),
});

type ProfileSettingsFormData = z.infer<typeof profileSettingsSchema>;

function getErrorMessage(error: unknown): string {
  if (typeof error === 'object' && error !== null && 'message' in error && typeof error.message === 'string') {
    return error.message;
  }
  return 'Please try again.';
}

export function UserProfileSettingsPage() {
  const { user } = useAuth();
  const { success: toastSuccess, error: toastError } = useToast();
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [loadFailed, setLoadFailed] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ProfileSettingsFormData>({
    resolver: zodResolver(profileSettingsSchema),
    defaultValues: {
      headline: '',
      location: '',
      target_role: '',
      years_experience: undefined,
    },
  });

  useEffect(() => {
    let active = true;

    api.profile.get()
      .then((profile) => {
        if (active) {
          reset({
            headline: profile.headline ?? '',
            location: profile.location ?? '',
            target_role: profile.target_role ?? '',
            years_experience: profile.years_experience,
          });
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setLoadFailed(true);
          toastError('Failed to load profile', getErrorMessage(error));
        }
      })
      .finally(() => {
        if (active) setIsLoading(false);
      });

    return () => {
      active = false;
    };
  }, [reset, toastError]);

  const onSubmit = async (data: ProfileSettingsFormData) => {
    setIsSaving(true);
    try {
      await api.profile.update(data);
      toastSuccess('Profile updated', 'Your profile settings have been saved.');
    } catch (error: unknown) {
      toastError('Failed to update', getErrorMessage(error));
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="w-full max-w-3xl mx-auto">
      <div className="mb-gutter-xl">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Profile Settings</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Manage your professional profile information</p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader title="Profile Information" subtitle="Update your headline, location, and target role" />
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-gutter-lg" aria-busy={isLoading || isSaving}>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <Input
                {...register('headline')}
                label="Professional Headline"
                placeholder="e.g., Senior ML Engineer | Python, Kubernetes"
                maxLength={240}
                error={errors.headline?.message}
              />
              <Input
                {...register('location')}
                label="Location"
                placeholder="e.g., San Francisco, CA / Remote"
                maxLength={160}
                error={errors.location?.message}
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <Input
                {...register('target_role')}
                label="Target Role"
                placeholder="e.g., Machine Learning Engineer"
                maxLength={160}
                error={errors.target_role?.message}
              />
              <Input
                {...register('years_experience', {
                  setValueAs: (value: string) => value === '' ? undefined : Number(value),
                })}
                label="Years of Experience"
                type="number"
                min={0}
                max={60}
                step={0.5}
                error={errors.years_experience?.message}
              />
            </div>

            <Button type="submit" variant="with-icon" loading={isSaving} disabled={isLoading || loadFailed}>
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">save</span>
              {isLoading ? 'Loading profile...' : 'Save Changes'}
            </Button>
          </form>
        </CardContent>
      </Card>

      <Card variant="elevated" padding="lg" className="mt-gutter-lg">
        <CardHeader title="Account Information" subtitle="Your account details" />
        <CardContent>
          <div className="space-y-gutter-md">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
              <div>
                <label className="block text-label-md text-light-outline mb-gutter-xs">Email</label>
                <p className="font-body text-body-md text-light-on-surface">{user?.email}</p>
              </div>
              <div>
                <label className="block text-label-md text-light-outline mb-gutter-xs">Name</label>
                <p className="font-body text-body-md text-light-on-surface">{user?.full_name}</p>
              </div>
            </div>
            <div>
              <label className="block text-label-md text-light-outline mb-gutter-xs">Member since</label>
              <p className="font-body text-body-md text-light-on-surface">{user?.created_at ? new Date(user.created_at).toLocaleDateString() : 'N/A'}</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}