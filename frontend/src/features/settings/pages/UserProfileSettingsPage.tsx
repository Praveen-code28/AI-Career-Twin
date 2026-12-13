/**
 * User Profile Settings Page - Placeholder
 */

import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { useAuth } from '../../../hooks/useAuth';
import { useToast } from '../../../components/feedback/Toaster';

const profileSettingsSchema = z.object({
  headline: z.string().max(240).optional(),
  location: z.string().max(160).optional(),
  target_role: z.string().max(160).optional(),
  years_experience: z.number().min(0).max(60).optional(),
});

type ProfileSettingsFormData = z.infer<typeof profileSettingsSchema>;

export function UserProfileSettingsPage() {
  const { user, refreshUser } = useAuth();
  const { success: toastSuccess, error: toastError } = useToast();

  const {
    register,
    handleSubmit,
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

  const onSubmit = async (data: ProfileSettingsFormData) => {
    try {
      // TODO: Call API to update profile
      toastSuccess('Profile updated', 'Your profile settings have been saved.');
      await refreshUser();
    } catch (error) {
      toastError('Failed to update', 'Please try again.');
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
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-gutter-lg">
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
                {...register('years_experience', { valueAsNumber: true })}
                label="Years of Experience"
                type="number"
                min={0}
                max={60}
                step={0.5}
                error={errors.years_experience?.message}
              />
            </div>

            <Button type="submit" variant="with-icon">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">save</span>
              Save Changes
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