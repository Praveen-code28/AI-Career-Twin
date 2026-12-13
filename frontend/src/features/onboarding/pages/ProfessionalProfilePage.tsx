/**
 * Onboarding - Professional Profile Page
 * Based on the CareerTwin AI Stitch design
 */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm, useFieldArray } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { clsx } from 'clsx';
import { useAuth } from '../../../hooks/useAuth';
import { useToast } from '../../../components/feedback/Toaster';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { Textarea } from '../../../components/common/Textarea';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { ProgressBar } from '../../../components/common/Progress';

const experienceSchema = z.object({
  company: z.string().min(1, 'Company is required'),
  title: z.string().min(1, 'Title is required'),
  start_date: z.string().min(1, 'Start date is required'),
  end_date: z.string().optional(),
  current: z.boolean().default(false),
  description: z.string().optional(),
  technologies: z.array(z.string()).default([]),
  achievements: z.array(z.string()).default([]),
});

const educationSchema = z.object({
  institution: z.string().min(1, 'Institution is required'),
  degree: z.string().min(1, 'Degree is required'),
  field_of_study: z.string().optional(),
  start_date: z.string().optional(),
  end_date: z.string().optional(),
  gpa: z.string().optional(),
});

const projectSchema = z.object({
  name: z.string().min(1, 'Project name is required'),
  description: z.string().optional(),
  technologies: z.array(z.string()).default([]),
  url: z.string().url('Must be a valid URL').optional().or(z.literal('')),
  role: z.string().optional(),
});

const skillSchema = z.object({
  name: z.string().min(1, 'Skill name is required'),
  category: z.string().optional(),
  proficiency: z.enum(['beginner', 'intermediate', 'advanced', 'expert']).optional(),
  evidence: z.array(z.string()).default([]),
});

const professionalProfileSchema = z.object({
  headline: z.string().max(240).optional(),
  location: z.string().max(160).optional(),
  summary: z.string().optional(),
  experience: z.array(experienceSchema).default([]),
  education: z.array(educationSchema).default([]),
  projects: z.array(projectSchema).default([]),
  skills: z.array(skillSchema).default([]),
});

type ProfessionalProfileFormData = z.input<typeof professionalProfileSchema>;
type ExperienceFormData = z.input<typeof experienceSchema>;
type EducationFormData = z.input<typeof educationSchema>;
type ProjectFormData = z.input<typeof projectSchema>;
type SkillFormData = z.input<typeof skillSchema>;

const PROFICIENCY_LEVELS = ['beginner', 'intermediate', 'advanced', 'expert'];
const SKILL_CATEGORIES = [
  'Programming Languages', 'Frameworks & Libraries', 'Cloud & DevOps', 'Databases',
  'Tools & Platforms', 'Methodologies', 'Domains', 'Soft Skills'
];

const DEFAULT_VALUES: ProfessionalProfileFormData = {
  headline: '',
  location: '',
  summary: '',
  experience: [],
  education: [],
  projects: [],
  skills: [],
};

export function ProfessionalProfilePage() {
  const navigate = useNavigate();
  const { user, refreshUser } = useAuth();
  const { success: toastSuccess, error: toastError } = useToast();
  const [isLoading, setIsLoading] = useState(false);
  const [activeSection, setActiveSection] = useState<'headline' | 'experience' | 'education' | 'projects' | 'skills'>('headline');

  const {
    register,
    control,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<ProfessionalProfileFormData>({
    resolver: zodResolver(professionalProfileSchema),
    defaultValues: DEFAULT_VALUES,
  });

  const { fields: experienceFields, append: appendExperience, remove: removeExperience } = useFieldArray({
    control,
    name: 'experience',
  });

  const { fields: educationFields, append: appendEducation, remove: removeEducation } = useFieldArray({
    control,
    name: 'education',
  });

  const { fields: projectFields, append: appendProject, remove: removeProject } = useFieldArray({
    control,
    name: 'projects',
  });

  const { fields: skillFields, append: appendSkill, remove: removeSkill } = useFieldArray({
    control,
    name: 'skills',
  });

  const onSubmit = async (data: ProfessionalProfileFormData) => {
    setIsLoading(true);
    try {
      // Update user profile
      await fetch('/api/v1/profile', {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('careertwin_access_token')}`,
        },
        body: JSON.stringify({
          headline: data.headline,
          location: data.location,
          preferences: {
            summary: data.summary,
            experience: data.experience,
            education: data.education,
            projects: data.projects,
            skills: data.skills,
          },
        }),
      });

      await refreshUser();
      toastSuccess('Profile saved!', 'Let\'s continue with your resume.');
      navigate('/onboarding/resume-import');
    } catch (error: unknown) {
      const err = error as { message?: string };
      toastError('Failed to save', err.message || 'Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  const addExperience = () => {
    appendExperience({
      company: '',
      title: '',
      start_date: '',
      end_date: '',
      current: false,
      description: '',
      technologies: [],
      achievements: [],
    });
  };

  const addEducation = () => {
    appendEducation({
      institution: '',
      degree: '',
      field_of_study: '',
      start_date: '',
      end_date: '',
      gpa: '',
    });
  };

  const addProject = () => {
    appendProject({
      name: '',
      description: '',
      technologies: [],
      url: '',
      role: '',
    });
  };

  const addSkill = () => {
    appendSkill({
      name: '',
      category: '',
      proficiency: 'intermediate',
      evidence: [],
    });
  };

  const renderHeadlineSection = () => (
    <div className="flex flex-col gap-gutter-lg">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
        <Input
          {...register('headline')}
          label="Professional Headline"
          placeholder="e.g., Senior ML Engineer | Python, Kubernetes"
          maxLength={240}
        />
        <Input
          {...register('location')}
          label="Location"
          placeholder="e.g., San Francisco, CA / Remote"
          maxLength={160}
        />
      </div>
      <div>
        <label className="block text-label-md text-light-on-surface mb-gutter-sm">Professional Summary</label>
        <Textarea
          {...register('summary')}
          rows={4}
          placeholder="Briefly describe your background, expertise, and career goals..."
        />
      </div>
    </div>
  );

  const renderExperienceSection = () => (
    <div className="flex flex-col gap-gutter-lg">
      <div className="flex items-center justify-between">
        <h3 className="font-title text-title-md text-light-on-surface">Work Experience</h3>
        <Button variant="secondary" size="sm" onClick={addExperience}>
          <span className="material-symbols-outlined text-[16px] mr-gutter-xs" aria-hidden="true">add</span>
          Add Experience
        </Button>
      </div>

      {experienceFields.length === 0 ? (
        <div className="text-center py-gutter-xl text-light-on-surface-variant">
          <span className="material-symbols-outlined text-[48px] block mb-gutter-sm">work_history</span>
          <p className="font-body text-body-md">No experience added yet</p>
          <p className="font-body text-body-sm mt-gutter-xs">Add your work history to build a complete profile</p>
        </div>
      ) : (
        <div className="space-y-gutter-lg">
          {experienceFields.map((field, index) => (
            <Card key={field.id} variant="interactive-2" padding="md" className="relative">
              <button
                type="button"
                onClick={() => removeExperience(index)}
                className="absolute top-gutter-sm right-gutter-sm p-gutter-xs rounded text-light-outline hover:text-light-error hover:bg-light-error-container transition-colors"
                aria-label="Remove experience"
              >
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">close</span>
              </button>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                <Input
                  {...register(`experience.${index}.company`)}
                  label="Company"
                  placeholder="Company name"
                  error={errors.experience?.[index]?.company?.message}
                />
                <Input
                  {...register(`experience.${index}.title`)}
                  label="Title"
                  placeholder="Job title"
                  error={errors.experience?.[index]?.title?.message}
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md">
                <Input
                  {...register(`experience.${index}.start_date`)}
                  label="Start Date"
                  type="month"
                  error={errors.experience?.[index]?.start_date?.message}
                />
                <Input
                  {...register(`experience.${index}.end_date`)}
                  label="End Date"
                  type="month"
                  disabled={watch(`experience.${index}.current`)}
                />
                <div className="flex items-end">
                  <label className="flex items-center gap-gutter-sm cursor-pointer">
                    <input
                      type="checkbox"
                      {...register(`experience.${index}.current`)}
                      className="w-4 h-4 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
                    />
                    <span className="font-body text-body-sm text-light-on-surface">Current role</span>
                  </label>
                </div>
              </div>

              <Textarea
                {...register(`experience.${index}.description`)}
                label="Description"
                placeholder="Key responsibilities and achievements"
                rows={3}
              />

              <div>
                <label className="block text-label-md text-light-on-surface mb-gutter-sm">Technologies</label>
                <div className="flex flex-wrap gap-gutter-sm">
                  {(watch(`experience.${index}.technologies`) || []).map((tech: string, techIndex: number) => (
                    <span key={techIndex} className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-sm bg-light-surface-container-low border border-light-outline-variant font-mono text-mono-sm text-light-on-surface">
                      {tech}
                      <button type="button" onClick={() => {
                        const techs = watch(`experience.${index}.technologies`) || [];
                        setValue(`experience.${index}.technologies`, techs.filter((_, i) => i !== techIndex));
                      }} className="ml-gutter-xs text-light-outline hover:text-light-error">
                        <span className="material-symbols-outlined text-[14px]" aria-hidden="true">close</span>
                      </button>
                    </span>
                  ))}
                  <button
                    type="button"
                    className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-sm border border-light-outline-variant text-light-on-surface-variant hover:border-light-primary hover:text-light-on-surface"
                    onClick={() => {
                      const tech = prompt('Enter technology:');
                      if (tech) {
                        const techs = watch(`experience.${index}.technologies`) || [];
                        setValue(`experience.${index}.technologies`, [...techs, tech]);
                      }
                    }}
                  >
                    <span className="material-symbols-outlined text-[16px]" aria-hidden="true">add</span>
                    Add Tech
                  </button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );

  const renderEducationSection = () => (
    <div className="flex flex-col gap-gutter-lg">
      <div className="flex items-center justify-between">
        <h3 className="font-title text-title-md text-light-on-surface">Education</h3>
        <Button variant="secondary" size="sm" onClick={addEducation}>
          <span className="material-symbols-outlined text-[16px] mr-gutter-xs" aria-hidden="true">add</span>
          Add Education
        </Button>
      </div>

      {educationFields.length === 0 ? (
        <div className="text-center py-gutter-xl text-light-on-surface-variant">
          <span className="material-symbols-outlined text-[48px] block mb-gutter-sm">school</span>
          <p className="font-body text-body-md">No education added yet</p>
        </div>
      ) : (
        <div className="space-y-gutter-lg">
          {educationFields.map((field, index) => (
            <Card key={field.id} variant="interactive-2" padding="md" className="relative">
              <button
                type="button"
                onClick={() => removeEducation(index)}
                className="absolute top-gutter-sm right-gutter-sm p-gutter-xs rounded text-light-outline hover:text-light-error hover:bg-light-error-container transition-colors"
                aria-label="Remove education"
              >
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">close</span>
              </button>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                <Input
                  {...register(`education.${index}.institution`)}
                  label="Institution"
                  placeholder="University or school name"
                  error={errors.education?.[index]?.institution?.message}
                />
                <Input
                  {...register(`education.${index}.degree`)}
                  label="Degree"
                  placeholder="e.g., B.S. Computer Science"
                  error={errors.education?.[index]?.degree?.message}
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md">
                <Input
                  {...register(`education.${index}.field_of_study`)}
                  label="Field of Study"
                  placeholder="e.g., Computer Science"
                />
                <Input
                  {...register(`education.${index}.start_date`)}
                  label="Start Date"
                  type="month"
                />
                <Input
                  {...register(`education.${index}.end_date`)}
                  label="End Date"
                  type="month"
                />
              </div>

              <Input
                {...register(`education.${index}.gpa`)}
                label="GPA (optional)"
                placeholder="e.g., 3.8/4.0"
              />
            </Card>
          ))}
        </div>
      )}
    </div>
  );

  const renderProjectsSection = () => (
    <div className="flex flex-col gap-gutter-lg">
      <div className="flex items-center justify-between">
        <h3 className="font-title text-title-md text-light-on-surface">Projects</h3>
        <Button variant="secondary" size="sm" onClick={addProject}>
          <span className="material-symbols-outlined text-[16px] mr-gutter-xs" aria-hidden="true">add</span>
          Add Project
        </Button>
      </div>

      {projectFields.length === 0 ? (
        <div className="text-center py-gutter-xl text-light-on-surface-variant">
          <span className="material-symbols-outlined text-[48px] block mb-gutter-sm">code_blocks</span>
          <p className="font-body text-body-md">No projects added yet</p>
        </div>
      ) : (
        <div className="space-y-gutter-lg">
          {projectFields.map((field, index) => (
            <Card key={field.id} variant="interactive-2" padding="md" className="relative">
              <button
                type="button"
                onClick={() => removeProject(index)}
                className="absolute top-gutter-sm right-gutter-sm p-gutter-xs rounded text-light-outline hover:text-light-error hover:bg-light-error-container transition-colors"
                aria-label="Remove project"
              >
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">close</span>
              </button>

              <Input
                {...register(`projects.${index}.name`)}
                label="Project Name"
                placeholder="Project name"
                error={errors.projects?.[index]?.name?.message}
              />

              <Textarea
                {...register(`projects.${index}.description`)}
                label="Description"
                placeholder="What did you build? What problem does it solve?"
                rows={3}
              />

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                <Input
                  {...register(`projects.${index}.url`)}
                  label="Project URL"
                  type="url"
                  placeholder="https://github.com/... or live demo"
                  error={errors.projects?.[index]?.url?.message}
                />
                <Input
                  {...register(`projects.${index}.role`)}
                  label="Your Role"
                  placeholder="e.g., Lead Developer, Solo Founder"
                />
              </div>

              <div>
                <label className="block text-label-md text-light-on-surface mb-gutter-sm">Technologies</label>
                <div className="flex flex-wrap gap-gutter-sm">
                  {(watch(`projects.${index}.technologies`) || []).map((tech: string, techIndex: number) => (
                    <span key={techIndex} className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-sm bg-light-surface-container-low border border-light-outline-variant font-mono text-mono-sm text-light-on-surface">
                      {tech}
                      <button type="button" onClick={() => {
                        const techs = watch(`projects.${index}.technologies`) || [];
                        setValue(`projects.${index}.technologies`, techs.filter((_, i) => i !== techIndex));
                      }} className="ml-gutter-xs text-light-outline hover:text-light-error">
                        <span className="material-symbols-outlined text-[14px]" aria-hidden="true">close</span>
                      </button>
                    </span>
                  ))}
                  <button
                    type="button"
                    className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-sm border border-light-outline-variant text-light-on-surface-variant hover:border-light-primary hover:text-light-on-surface"
                    onClick={() => {
                      const tech = prompt('Enter technology:');
                      if (tech) {
                        const techs = watch(`projects.${index}.technologies`) || [];
                        setValue(`projects.${index}.technologies`, [...techs, tech]);
                      }
                    }}
                  >
                    <span className="material-symbols-outlined text-[16px]" aria-hidden="true">add</span>
                    Add Tech
                  </button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );

  const renderSkillsSection = () => (
    <div className="flex flex-col gap-gutter-lg">
      <div className="flex items-center justify-between">
        <h3 className="font-title text-title-md text-light-on-surface">Skills</h3>
        <Button variant="secondary" size="sm" onClick={addSkill}>
          <span className="material-symbols-outlined text-[16px] mr-gutter-xs" aria-hidden="true">add</span>
          Add Skill
        </Button>
      </div>

      {skillFields.length === 0 ? (
        <div className="text-center py-gutter-xl text-light-on-surface-variant">
          <span className="material-symbols-outlined text-[48px] block mb-gutter-sm">psychology</span>
          <p className="font-body text-body-md">No skills added yet</p>
        </div>
      ) : (
        <div className="space-y-gutter-lg">
          {skillFields.map((field, index) => (
            <Card key={field.id} variant="interactive-2" padding="md" className="relative">
              <button
                type="button"
                onClick={() => removeSkill(index)}
                className="absolute top-gutter-sm right-gutter-sm p-gutter-xs rounded text-light-outline hover:text-light-error hover:bg-light-error-container transition-colors"
                aria-label="Remove skill"
              >
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">close</span>
              </button>

              <div className="grid grid-cols-1 sm:grid-cols-4 gap-gutter-md">
                <Input
                  {...register(`skills.${index}.name`)}
                  label="Skill Name"
                  placeholder="e.g., Python, React, Kubernetes"
                  error={errors.skills?.[index]?.name?.message}
                />
                <Input
                  {...register(`skills.${index}.category`)}
                  label="Category"
                  placeholder="Category"
                  list="skill-categories"
                />
                <select
                  {...register(`skills.${index}.proficiency`)}
                  className="w-full rounded border border-light-outline-variant bg-light-surface text-light-on-surface px-gutter-md py-gutter-sm focus:outline-none focus:ring-1 focus:ring-light-primary focus:border-light-primary"
                >
                  {PROFICIENCY_LEVELS.map((level) => (
                    <option key={level} value={level}>{level.charAt(0).toUpperCase() + level.slice(1)}</option>
                  ))}
                </select>
              </div>

              <datalist id="skill-categories">
                {SKILL_CATEGORIES.map((cat) => <option key={cat} value={cat} />)}
              </datalist>
            </Card>
          ))}
        </div>
      )}
    </div>
  );

  const sections = [
    { id: 'headline', label: 'Headline', icon: 'badge', render: renderHeadlineSection },
    { id: 'experience', label: 'Experience', icon: 'work_history', render: renderExperienceSection },
    { id: 'education', label: 'Education', icon: 'school', render: renderEducationSection },
    { id: 'projects', label: 'Projects', icon: 'code_blocks', render: renderProjectsSection },
    { id: 'skills', label: 'Skills', icon: 'psychology', render: renderSkillsSection },
  ];

  return (
    <div className="w-full max-w-4xl mx-auto">
      {/* Progress Header */}
      <div className="mb-gutter-xl">
        <div className="flex items-center justify-between mb-gutter-sm">
          <h1 className="font-headline text-headline-md text-light-on-surface">Professional Profile</h1>
        </div>
        <p className="font-body text-body-md text-light-on-surface-variant">
          Build your professional profile. You can skip sections and update them later.
        </p>
      </div>

      {/* Section Navigation */}
      <div className="mb-gutter-lg overflow-x-auto">
        <nav className="flex gap-gutter-sm" aria-label="Profile sections">
          {sections.map((section) => (
            <button
              key={section.id}
              type="button"
              onClick={() => setActiveSection(section.id as typeof activeSection)}
              className={clsx(
                'flex items-center gap-gutter-sm px-gutter-md py-gutter-sm rounded-lg border transition-colors duration-state-change whitespace-nowrap',
                activeSection === section.id
                  ? 'bg-light-primary-container text-light-on-primary-container border-light-primary'
                  : 'text-light-on-surface-variant border-light-outline-variant hover:bg-light-surface-container-low hover:border-light-primary'
              )}
            >
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">{section.icon}</span>
              <span className="font-label text-label-md">{section.label}</span>
            </button>
          ))}
        </nav>
      </div>

      <Card variant="elevated" padding="lg">
        <form onSubmit={handleSubmit(onSubmit)} noValidate>
          <div className="min-h-[400px]">
            {sections.find((s) => s.id === activeSection)?.render()}
          </div>

          {/* Navigation */}
          <div className="flex items-center justify-between pt-gutter-lg border-t border-light-outline-variant mt-gutter-lg">
            <Button type="button" variant="secondary" onClick={() => navigate('/onboarding/career-goals')}>
              <span className="material-symbols-outlined text-[18px] mr-gutter-sm" aria-hidden="true">chevron_left</span>
              Back
            </Button>

            <Button type="submit" loading={isLoading} className="w-full sm:w-auto">
              <span className="material-symbols-outlined text-[18px] mr-gutter-sm" aria-hidden="true">check</span>
              Complete Profile
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}