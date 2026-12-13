/**
 * Onboarding - Profile Review Page
 * Based on the CareerTwin AI Stitch design
 */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { clsx } from 'clsx';
import { useAuth } from '../../../hooks/useAuth';
import { useToast } from '../../../components/feedback/Toaster';
import { Button } from '../../../components/common/Button';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Badge, StatusBadge } from '../../../components/common/Badge';
import { ProgressBar } from '../../../components/common/Progress';
import { api } from '../../../services/api/client';
import type { CareerTwin, ResumeAnalysis } from '../../../types/api';

export function ProfileReviewPage() {
  const navigate = useNavigate();
  const { user, refreshUser } = useAuth();
  const { success: toastSuccess, error: toastError } = useToast();
  const [isLoading, setIsLoading] = useState(false);
  const [isGeneratingTwin, setIsGeneratingTwin] = useState(false);
  const [careerTwin, setCareerTwin] = useState<CareerTwin | null>(null);
  const [resumeAnalysis, setResumeAnalysis] = useState<ResumeAnalysis | null>(null);
  const [activeTab, setActiveTab] = useState<'overview' | 'resume' | 'skills' | 'twin'>('overview');

  // Fetch existing data
  const fetchData = async () => {
    try {
      // Get profile
      const profileResponse = await fetch('/api/v1/profile', {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('careertwin_access_token')}` },
      });
      if (profileResponse.ok) {
        const profile = await profileResponse.json();
        // Profile data loaded
      }

      // Get latest resume analysis
      const sessionsResponse = await fetch('/api/v1/sessions', {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('careertwin_access_token')}` },
      });
      // This would need a sessions endpoint - for now use mock
    } catch (error) {
      console.error('Failed to fetch data:', error);
    }
  };

  // Mock data for demonstration
  const mockResumeAnalysis: ResumeAnalysis = {
    resume: {
      candidate_name: 'Alex Morgan',
      headline: 'Machine Learning Engineer',
      contact: { email: 'alex.morgan@email.com', location: 'San Francisco, CA' },
      experience: [
        { company: 'TechCorp', title: 'ML Engineer', start_date: '2022-01', end_date: '2024-01', description: 'Built ML pipelines', technologies: ['Python', 'TensorFlow', 'Kubernetes'], achievements: ['Improved model accuracy by 15%'] },
        { company: 'StartupXYZ', title: 'Junior ML Engineer', start_date: '2020-06', end_date: '2021-12', description: 'Developed recommendation systems', technologies: ['Python', 'PyTorch', 'AWS'], achievements: ['Reduced inference latency by 40%'] },
      ],
      education: [
        { institution: 'Stanford University', degree: 'M.S.', field_of_study: 'Computer Science', start_date: '2018', end_date: '2020' },
        { institution: 'UC Berkeley', degree: 'B.S.', field_of_study: 'Computer Science', start_date: '2014', end_date: '2018' },
      ],
      projects: [
        { name: 'ML Feature Store', description: 'Built a feature store for ML pipelines', technologies: ['Python', 'Redis', 'Kafka'], role: 'Lead' },
        { name: 'Real-time Fraud Detection', description: 'Streaming fraud detection system', technologies: ['Python', 'Flink', 'Cassandra'], role: 'Core Contributor' },
      ],
      skills: [
        { name: 'Python', category: 'Programming Languages', proficiency: 'expert' },
        { name: 'TensorFlow', category: 'Frameworks', proficiency: 'advanced' },
        { name: 'Kubernetes', category: 'Cloud & DevOps', proficiency: 'intermediate' },
        { name: 'SQL', category: 'Databases', proficiency: 'advanced' },
        { name: 'Machine Learning', category: 'Domains', proficiency: 'expert' },
      ],
      resume_id: 'res_123',
    },
    ats: { overall: 78, keyword_coverage: 0.72, subscores: { formatting: 85, keywords: 72, experience: 80 }, missing_keywords: ['MLOps', 'Feature Store'], recommendations: ['Add MLOps experience', 'Highlight feature store project'] },
    skills: { groups: [{ category: 'Programming Languages', skills: [{ name: 'Python' }, { name: 'SQL' }] }, { category: 'ML Frameworks', skills: [{ name: 'TensorFlow' }, { name: 'PyTorch' }] }], total: 12 },
    warnings: [],
  };

  const mockCareerTwin: CareerTwin = {
    target_role: 'Machine Learning Engineer',
    match_score: 74,
    readiness: 'close',
    gaps: [
      { skill: 'MLOps', current_level: 'none' as const, required_level: 'working' as const, priority: 'high' as const, weight: 0.25 },
      { skill: 'Feature Store', current_level: 'basic' as const, required_level: 'working' as const, priority: 'high' as const, weight: 0.2 },
      { skill: 'Model Monitoring', current_level: 'none' as const, required_level: 'working' as const, priority: 'medium' as const, weight: 0.15 },
      { skill: 'Kubernetes', current_level: 'working' as const, required_level: 'proficient' as const, priority: 'medium' as const, weight: 0.15 },
      { skill: 'ML System Design', current_level: 'basic' as const, required_level: 'working' as const, priority: 'high' as const, weight: 0.25 },
    ],
    trajectory: [
      { week: 1, readiness: 58, interview_score: 52 },
      { week: 2, readiness: 62, interview_score: 55 },
      { week: 3, readiness: 65, interview_score: 58 },
      { week: 4, readiness: 69, interview_score: 60 },
      { week: 5, readiness: 71, interview_score: 63 },
      { week: 6, readiness: 74, interview_score: 66 },
    ],
    recommendations: [
      'Complete MLOps certification',
      'Build end-to-end ML pipeline project',
      'Study ML system design patterns',
    ],
    strengths: [
      'Strong Python and ML fundamentals',
      'Production ML experience',
      'Good academic background',
    ],
  };

  const handleGenerateTwin = async () => {
    if (!user) return;
    setIsGeneratingTwin(true);
    try {
      const response = await api.career.generateTwin({
        target_role: 'Machine Learning Engineer',
        include_trends: true,
        allow_cloud: false,
      });
      setCareerTwin(response.career_twin);
      toastSuccess('Career Twin created!', 'Your personalized career analysis is ready.');
    } catch (error: unknown) {
      const err = error as { message?: string };
      toastError('Failed to generate', err.message || 'Please try again.');
    } finally {
      setIsGeneratingTwin(false);
    }
  };

  const handleComplete = async () => {
    setIsLoading(true);
    try {
      toastSuccess('Onboarding complete!', 'Welcome to CareerTwin AI.');
      navigate('/dashboard');
    } catch (error) {
      toastError('Error', 'Failed to complete onboarding.');
    } finally {
      setIsLoading(false);
    }
  };

  const tabs = [
    { id: 'overview', label: 'Overview', icon: 'dashboard' },
    { id: 'resume', label: 'Resume Analysis', icon: 'description' },
    { id: 'skills', label: 'Skills', icon: 'psychology' },
    { id: 'twin', label: 'Career Twin', icon: 'badge' },
  ];

  return (
    <div className="w-full max-w-5xl mx-auto">
      {/* Progress Header */}
      <div className="mb-gutter-xl">
        <div className="flex items-center justify-between mb-gutter-sm">
          <h1 className="font-headline text-headline-md text-light-on-surface">Review & Complete</h1>
          <Badge variant="success" size="sm">Ready to continue</Badge>
        </div>
        <p className="font-body text-body-md text-light-on-surface-variant">
          Review your profile and generate your Career Twin to unlock personalized insights.
        </p>
      </div>

      {/* Tab Navigation */}
      <div className="mb-gutter-lg overflow-x-auto">
        <div className="flex gap-gutter-sm" role="tablist">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              role="tab"
              aria-selected={activeTab === tab.id}
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              className={clsx(
                'flex items-center gap-gutter-sm px-gutter-md py-gutter-sm rounded-lg border transition-colors duration-state-change whitespace-nowrap',
                activeTab === tab.id
                  ? 'bg-light-primary-container text-light-on-primary-container border-light-primary'
                  : 'text-light-on-surface-variant border-light-outline-variant hover:bg-light-surface-container-low hover:border-light-primary'
              )}
            >
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">{tab.icon}</span>
              <span className="font-label text-label-md">{tab.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Tab Content */}
      <Card variant="elevated" padding="lg">
        {activeTab === 'overview' && (
          <div className="space-y-gutter-lg">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-gutter-md">
              <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant">
                <p className="font-label text-label-md text-light-outline">Profile Completeness</p>
                <p className="font-headline text-headline-md text-light-primary tabular-nums">84%</p>
              </div>
              <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant">
                <p className="font-label text-label-md text-light-outline">Resume ATS Score</p>
                <p className="font-headline text-headline-md text-light-secondary tabular-nums">78%</p>
              </div>
              <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant">
                <p className="font-label text-label-md text-light-outline">Skills Identified</p>
                <p className="font-headline text-headline-md text-light-on-surface tabular-nums">12</p>
              </div>
              <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant">
                <p className="font-label text-label-md text-light-outline">Experience Entries</p>
                <p className="font-headline text-headline-md text-light-on-surface tabular-nums">2</p>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-gutter-lg">
              <div>
                <h3 className="font-title text-title-sm text-light-on-surface mb-gutter-sm">Target Role</h3>
                <p className="font-body text-body-md text-light-on-surface">Machine Learning Engineer</p>
              </div>
              <div>
                <h3 className="font-title text-title-sm text-light-on-surface mb-gutter-sm">Location</h3>
                <p className="font-body text-body-md text-light-on-surface">San Francisco, CA / Remote</p>
              </div>
              <div>
                <h3 className="font-title text-title-sm text-light-on-surface mb-gutter-sm">Experience Level</h3>
                <p className="font-body text-body-md text-light-on-surface">Mid Level (3-6 years)</p>
              </div>
              <div>
                <h3 className="font-title text-title-sm text-light-on-surface mb-gutter-sm">Work Preference</h3>
                <p className="font-body text-body-md text-light-on-surface">Full-time, Hybrid</p>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'resume' && mockResumeAnalysis && (
          <div className="space-y-gutter-lg">
            <div className="flex items-center justify-between">
              <h3 className="font-title text-title-md text-light-on-surface">Resume Analysis Results</h3>
              <StatusBadge label="AI Generated" variant="ai-generated" />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md">
              <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant text-center">
                <p className="font-headline text-headline-lg text-light-primary tabular-nums">{mockResumeAnalysis.ats.overall}%</p>
                <p className="font-label text-label-sm text-light-outline">ATS Score</p>
              </div>
              <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant text-center">
                <p className="font-headline text-headline-lg text-light-secondary tabular-nums">{Math.round(mockResumeAnalysis.ats.keyword_coverage * 100)}%</p>
                <p className="font-label text-label-sm text-light-outline">Keyword Coverage</p>
              </div>
              <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant text-center">
                <p className="font-headline text-headline-lg text-light-on-surface tabular-nums">{mockResumeAnalysis.skills.total}</p>
                <p className="font-label text-label-sm text-light-outline">Total Skills</p>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-gutter-lg">
              <div>
                <h4 className="font-title text-title-sm text-light-on-surface mb-gutter-sm">Strengths</h4>
                <ul className="space-y-gutter-xs">
                  {mockResumeAnalysis.ats.recommendations.slice(0, 3).map((rec, i) => (
                    <li key={i} className="flex items-start gap-gutter-sm text-body-sm text-light-on-surface-variant">
                      <span className="material-symbols-outlined text-light-success text-[16px] mt-0.5 shrink-0">check</span>
                      {rec}
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <h4 className="font-title text-title-sm text-light-on-surface mb-gutter-sm">Areas for Improvement</h4>
                <ul className="space-y-gutter-xs">
                  {mockResumeAnalysis.ats.missing_keywords.slice(0, 3).map((kw, i) => (
                    <li key={i} className="flex items-start gap-gutter-sm text-body-sm text-light-on-surface-variant">
                      <span className="material-symbols-outlined text-light-warning text-[16px] mt-0.5 shrink-0">warning</span>
                      Missing keyword: {kw}
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            <div>
              <h4 className="font-title text-title-sm text-light-on-surface mb-gutter-sm">Extracted Experience</h4>
              <div className="space-y-gutter-md">
                {mockResumeAnalysis.resume.experience.map((exp, i) => (
                  <div key={i} className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant">
                    <div className="flex items-start justify-between gap-gutter-md">
                      <div>
                        <p className="font-title text-title-sm text-light-on-surface">{exp.title}</p>
                        <p className="font-body text-body-sm text-light-outline">{exp.company} · {exp.start_date} – {exp.end_date || 'Present'}</p>
                      </div>
                      <div className="flex flex-wrap gap-gutter-xs">
                        {exp.technologies.slice(0, 4).map((tech, ti) => (
                          <span key={ti} className="inline-flex items-center px-gutter-xs py-gutter-xs rounded-xs bg-light-surface text-light-on-surface font-mono text-mono-sm">{tech}</span>
                        ))}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'skills' && mockResumeAnalysis && (
          <div className="space-y-gutter-lg">
            <div className="flex items-center justify-between">
              <h3 className="font-title text-title-md text-light-on-surface">Skills Inventory</h3>
              <StatusBadge label="Extracted from Resume" variant="verified" />
            </div>

            <div className="space-y-gutter-md">
              {mockResumeAnalysis.skills.groups.map((group) => (
                <div key={group.category}>
                  <h4 className="font-title text-title-sm text-light-on-surface mb-gutter-sm">{group.category}</h4>
                  <div className="flex flex-wrap gap-gutter-sm">
                    {group.skills.map((skill, i) => (
                      <Badge key={i} variant="neutral" size="sm">{skill.name}</Badge>
                    ))}
                  </div>
                </div>
              ))}
            </div>

            <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant">
              <p className="font-body text-body-sm text-light-on-surface-variant">
                <span className="font-label">Tip:</span> You can add more skills manually in your profile settings or by uploading additional documents.
              </p>
            </div>
          </div>
        )}

        {activeTab === 'twin' && (
          <div className="space-y-gutter-lg">
            {careerTwin ? (
              <>
                <div className="flex items-center justify-between">
                  <h3 className="font-title text-title-md text-light-on-surface">Career Twin Analysis</h3>
                  <StatusBadge label="AI Generated" variant="ai-generated" />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md">
                  <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant text-center">
                    <p className="font-headline text-headline-lg text-light-primary tabular-nums">{careerTwin.match_score}%</p>
                    <p className="font-label text-label-sm text-light-outline">Match Score</p>
                  </div>
                  <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant text-center">
                    <p className="font-headline text-headline-lg text-light-secondary tabular-nums">{careerTwin.readiness}</p>
                    <p className="font-label text-label-sm text-light-outline">Readiness</p>
                  </div>
                  <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant text-center">
                    <p className="font-headline text-headline-lg text-light-on-surface tabular-nums">{careerTwin.gaps.length}</p>
                    <p className="font-label text-label-sm text-light-outline">Skill Gaps</p>
                  </div>
                </div>

                <div>
                  <h4 className="font-title text-title-sm text-light-on-surface mb-gutter-sm">Priority Skill Gaps</h4>
                  <div className="space-y-gutter-sm">
                    {careerTwin.gaps.slice(0, 5).map((gap, i) => (
                      <div key={i} className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant">
                        <div className="flex items-center justify-between gap-gutter-md">
                          <div className="flex items-center gap-gutter-sm">
                            <Badge variant="dot" dotColor={gap.priority === 'high' ? 'error' : gap.priority === 'medium' ? 'warning' : 'success'} size="sm">
                              {gap.priority}
                            </Badge>
                            <span className="font-title text-title-sm text-light-on-surface">{gap.skill}</span>
                          </div>
                          <div className="flex items-center gap-gutter-md text-light-on-surface-variant">
                            <span className="font-body text-body-sm">Current: {gap.current_level}</span>
                            <span className="material-symbols-outlined text-[16px]">arrow_forward</span>
                            <span className="font-body text-body-sm text-light-primary">Target: {gap.required_level}</span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h4 className="font-title text-title-sm text-light-on-surface mb-gutter-sm">Recommendations</h4>
                  <ul className="space-y-gutter-xs">
                    {careerTwin.recommendations.map((rec, i) => (
                      <li key={i} className="flex items-start gap-gutter-sm text-body-sm text-light-on-surface-variant">
                        <span className="material-symbols-outlined text-light-primary text-[16px] mt-0.5 shrink-0">arrow_forward</span>
                        {rec}
                      </li>
                    ))}
                  </ul>
                </div>
              </>
            ) : (
              <div className="text-center py-gutter-xl">
                <div className="w-16 h-16 mx-auto mb-gutter-lg rounded-full bg-light-primary-container flex items-center justify-center">
                  <span className="material-symbols-outlined text-[32px] text-light-primary">psychology</span>
                </div>
                <h3 className="font-headline text-headline-md text-light-on-surface">Generate your Career Twin</h3>
                <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm max-w-md mx-auto">
                  Create an AI-powered analysis of your profile against your target role to discover skill gaps and get personalized recommendations.
                </p>
                <Button variant="with-icon" size="lg" onClick={handleGenerateTwin} loading={isGeneratingTwin} className="mt-gutter-lg">
                  <span className="material-symbols-outlined text-[18px]" aria-hidden="true">psychology</span>
                  Generate Career Twin
                </Button>
              </div>
            )}
          </div>
        )}

        {/* Navigation */}
        <div className="flex items-center justify-between pt-gutter-lg border-t border-light-outline-variant mt-gutter-lg">
          <Button type="button" variant="secondary" onClick={() => navigate('/onboarding/resume-import')}>
            <span className="material-symbols-outlined text-[18px] mr-gutter-sm" aria-hidden="true">chevron_left</span>
            Back
          </Button>

          <Button type="button" onClick={handleComplete} loading={isLoading} className="w-full sm:w-auto">
            <span className="material-symbols-outlined text-[18px] mr-gutter-sm" aria-hidden="true">check</span>
            Complete Onboarding
          </Button>
        </div>
      </Card>
    </div>
  );
}