/**
 * Main Dashboard Page
 * Based on the CareerTwin AI Stitch design
 */

import { useState } from 'react';
import { Link } from 'react-router-dom';
import { clsx } from 'clsx';
import { useAuth } from '../../../hooks/useAuth';
import { useToast } from '../../../components/feedback/Toaster';
import { Button } from '../../../components/common/Button';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Badge, StatusBadge } from '../../../components/common/Badge';
import { ProgressBar, SkillProgress } from '../../../components/common/Progress';

export function DashboardPage() {
  const { user } = useAuth();
  const { success: toastSuccess, error: toastError } = useToast();
  const [activeTab, setActiveTab] = useState<'skills' | 'roadmap'>('skills');

  // Mock data for now
  const mockData = {
    careerTwin: {
      target_role: 'Machine Learning Engineer',
      match_score: 74,
      readiness: 'close' as const,
      gaps: [
        { skill: 'MLOps', current_level: 'none' as const, required_level: 'working' as const, priority: 'high' as const, weight: 0.25 },
        { skill: 'Feature Store', current_level: 'basic' as const, required_level: 'working' as const, priority: 'high' as const, weight: 0.2 },
        { skill: 'Model Monitoring', current_level: 'none' as const, required_level: 'working' as const, priority: 'medium' as const, weight: 0.15 },
        { skill: 'Kubernetes', current_level: 'intermediate' as const, required_level: 'advanced' as const, priority: 'medium' as const, weight: 0.15 },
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
    },
    recentInterviews: [
      { interview_id: 'int_1', role: 'ML Engineer', interview_type: 'technical', status: 'completed', created_at: '2024-01-15T10:00:00Z', scorecard: { aggregate_score: 7.5 } },
      { interview_id: 'int_2', role: 'Backend Engineer', interview_type: 'system_design', status: 'completed', created_at: '2024-01-10T14:00:00Z', scorecard: { aggregate_score: 8.2 } },
    ],
    roadmap: {
      phases: [
        { order: 1, name: 'Foundations', duration_weeks: 2, objectives: ['MLOps fundamentals', 'Docker & Kubernetes basics'], estimated_hours: 16 },
        { order: 2, name: 'Core Skills', duration_weeks: 4, objectives: ['Feature store implementation', 'Model monitoring'], estimated_hours: 32 },
        { order: 3, name: 'Advanced', duration_weeks: 4, objectives: ['ML system design', 'Production ML patterns'], estimated_hours: 32 },
      ],
      milestones: [
        { week: 2, title: 'MLOps Certified', outcome: 'Complete MLOps certification' },
        { week: 4, title: 'Feature Store Project', outcome: 'Deploy feature store' },
        { week: 8, title: 'Production ML System', outcome: 'End-to-end ML pipeline' },
      ],
      total_hours: 80,
    },
  };

  const getInitials = (name?: string) => {
    if (!name) return 'U';
    return name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2);
  };

  return (
    <div className="flex-1 w-full max-w-7xl mx-auto p-gutter-base lg:p-gutter-lg flex flex-col gap-gutter-lg">
      {/* Page Header */}
      <section className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-base">
        <div className="flex flex-col gap-gutter-xs">
          <div className="flex flex-wrap items-center gap-gutter-sm">
            <h1 className="font-headline text-headline-lg text-light-on-surface text-balance">Good morning, {user?.full_name?.split(' ')[0] || 'there'}</h1>
            {user && (
              <StatusBadge label={user.full_name || 'User'} variant="verified" />
            )}
          </div>
          <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
            Here is your career intelligence overview.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-gutter-sm">
          <Link to="/interviews/configure">
            <Button variant="secondary">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">mic</span>
              <span className="font-label text-label-lg">Start interview</span>
            </Button>
          </Link>
          <Link to="/resume-intelligence">
            <Button variant="with-icon">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">upload_file</span>
              <span className="font-label text-label-lg">Analyze resume</span>
            </Button>
          </Link>
        </div>
      </section>

      {/* Quick Actions Strip */}
      <section aria-label="Quick actions" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-gutter-md">
        <Link to="/resume-intelligence" className="bg-light-surface border border-light-outline-variant rounded-lg p-gutter-base flex items-center gap-gutter-md hover:border-light-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary transition-colors duration-state-change">
          <div className="w-9 h-9 rounded bg-light-primary-container text-light-on-primary-container flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">description</span>
          </div>
          <div className="min-w-0">
            <p className="font-title text-title-sm text-light-on-surface">Analyze Resume</p>
            <p className="font-label text-label-md text-light-outline">ATS &amp; structure</p>
          </div>
        </Link>

        <Link to="/future-skills" className="bg-light-surface border border-light-outline-variant rounded-lg p-gutter-base flex items-center gap-gutter-md hover:border-light-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary transition-colors duration-state-change">
          <div className="w-9 h-9 rounded bg-light-secondary-container text-light-on-secondary-container flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">troubleshoot</span>
          </div>
          <div className="min-w-0">
            <p className="font-title text-title-sm text-light-on-surface">Find Skill Gaps</p>
            <p className="font-label text-label-md text-light-outline">ML Engineer matrix</p>
          </div>
        </Link>

        <Link to="/interviews" className="bg-light-surface border border-light-outline-variant rounded-lg p-gutter-base flex items-center gap-gutter-md hover:border-light-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary transition-colors duration-state-change">
          <div className="w-9 h-9 rounded bg-light-primary-container text-light-on-primary-container flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">mic</span>
          </div>
          <div className="min-w-0">
            <p className="font-title text-title-sm text-light-on-surface">Start Interview</p>
            <p className="font-label text-label-md text-light-outline">AI simulation</p>
          </div>
        </Link>

        <Link to="/project-audit" className="bg-light-surface border border-light-outline-variant rounded-lg p-gutter-base flex items-center gap-gutter-md hover:border-light-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary transition-colors duration-state-change">
          <div className="w-9 h-9 rounded bg-light-secondary-container text-light-on-secondary-container flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">code_blocks</span>
          </div>
          <div className="min-w-0">
            <p className="font-title text-title-sm text-light-on-surface">Audit Project</p>
            <p className="font-label text-label-md text-light-outline">Code &amp; ML review</p>
          </div>
        </Link>

        <Link to="/company-match" className="bg-light-surface border border-light-outline-variant rounded-lg p-gutter-base flex items-center gap-gutter-md hover:border-light-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary transition-colors duration-state-change">
          <div className="w-9 h-9 rounded bg-light-primary-container text-light-on-primary-container flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">apartment</span>
          </div>
          <div className="min-w-0">
            <p className="font-title text-title-sm text-light-on-surface">Explore Companies</p>
            <p className="font-label text-label-md text-light-outline">Role fit research</p>
          </div>
        </Link>
      </section>

      {/* Primary 12-Column Workspace Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg items-start">
        {/* Left Main Column (8 cols) */}
        <div className="lg:col-span-8 flex flex-col gap-gutter-lg">
          {/* Career Twin Overview */}
          <section className="bg-light-surface border border-light-outline-variant rounded-lg p-gutter-lg flex flex-col gap-gutter-base">
            <header className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm pb-gutter-base border-b border-light-outline-variant">
              <div>
                <h2 className="font-title text-title-lg text-light-on-surface">Career twin overview</h2>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  {mockData.careerTwin.target_role}
                </p>
              </div>
              <div className="flex items-center gap-gutter-sm">
                <span className="font-label text-label-md text-light-on-surface-variant">Profile completeness</span>
                <span className="font-mono text-mono-md text-light-primary tabular-nums">84%</span>
              </div>
            </header>

            {/* Completeness Bar */}
            <ProgressBar value={84} max={100} size="md" showValue={false} variant="primary" />

            {/* Top Skills & Readiness Indicators */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg pt-gutter-xs">
              {/* Top Verified Skills */}
              <div className="flex flex-col gap-gutter-sm">
                <h3 className="font-title text-title-sm text-light-on-surface">Top verified skills</h3>
                <div className="flex flex-wrap gap-gutter-sm">
                  {['Python', 'SQL', 'Machine Learning', 'Pandas', 'FastAPI', 'TensorFlow', 'Kubernetes', 'AWS'].map((skill, i) => (
                    <span key={i} className="inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-sm bg-light-surface-container-low border border-light-outline-variant font-mono text-mono-sm text-light-on-surface">{skill}</span>
                  ))}
                </div>
                <p className="font-body text-body-sm text-light-outline">
                  Backed by 2 audited projects and M.S. Computer Science coursework.
                </p>
              </div>

              {/* Career Readiness Indicators */}
              <div className="flex flex-col gap-gutter-md">
                <h3 className="font-title text-title-sm text-light-on-surface">Career readiness indicators</h3>
                <div className="flex flex-col gap-gutter-sm">
                  <SkillProgress skill="Technical skill alignment" current={74} target={85} max={100} />
                  <SkillProgress skill="Resume &amp; ATS clarity" current={78} target={85} max={100} />
                  <SkillProgress skill="Interview readiness" current={66} target={80} max={100} />
                </div>
              </div>
            </div>
          </section>

          {/* Career Development Snapshot */}
          <section className="bg-light-surface border border-light-outline-variant rounded-lg p-gutter-lg flex flex-col gap-gutter-base">
            <header className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
              <div>
                <h2 className="font-title text-title-lg text-light-on-surface">Career development snapshot</h2>
                <p className="font-body text-body-sm text-light-on-surface-variant">Current proficiency vs. {mockData.careerTwin.target_role} benchmark</p>
              </div>
              <div role="tablist" aria-label="Snapshot view" className="inline-flex items-center p-gutter-xs rounded bg-light-surface-container-low border border-light-outline-variant shrink-0">
                <button role="tab" aria-selected={activeTab === 'skills'} onClick={() => setActiveTab('skills')} className={clsx('px-gutter-md py-gutter-xs rounded-sm font-label text-label-md whitespace-nowrap', activeTab === 'skills' ? 'bg-light-surface text-light-on-surface border border-light-outline-variant' : 'text-light-on-surface-variant hover:text-light-on-surface')}>Skill gaps</button>
                <button role="tab" aria-selected={activeTab === 'roadmap'} onClick={() => setActiveTab('roadmap')} className={clsx('px-gutter-md py-gutter-xs rounded-sm font-label text-label-md whitespace-nowrap', activeTab === 'roadmap' ? 'bg-light-surface text-light-on-surface border border-light-outline-variant' : 'text-light-on-surface-variant hover:text-light-on-surface')}>Roadmap</button>
              </div>
            </header>

            {activeTab === 'skills' && (
              <div role="tabpanel" className="flex flex-col gap-gutter-base">
                <div className="flex items-center gap-gutter-lg">
                  <div className="flex items-center gap-gutter-xs">
                    <span className="w-2.5 h-2.5 rounded-xs bg-light-primary inline-block"></span>
                    <span className="font-label text-label-md text-light-on-surface-variant">Current level</span>
                  </div>
                  <div className="flex items-center gap-gutter-xs">
                    <span className="w-2.5 h-2.5 rounded-xs bg-light-surface-container-highest inline-block"></span>
                    <span className="font-label text-label-md text-light-on-surface-variant">Role target</span>
                  </div>
                </div>

                <div className="flex flex-col gap-gutter-md">
                  <SkillProgress skill="Python &amp; Data" current={82} target={88} max={100} />
                  <SkillProgress skill="SQL &amp; Pipelines" current={68} target={85} max={100} />
                  <SkillProgress skill="ML Modeling" current={76} target={85} max={100} />
                  <SkillProgress skill="FastAPI &amp; Serving" current={72} target={80} max={100} />
                  <SkillProgress skill="ML System Design" current={45} target={80} max={100} />
                </div>

                {/* Readiness Trajectory Chart */}
                <div className="pt-gutter-base border-t border-light-outline-variant flex flex-col gap-gutter-sm">
                  <div className="flex flex-wrap items-center justify-between gap-gutter-sm">
                    <span className="font-title text-title-sm text-light-on-surface">6-week readiness trajectory</span>
                    <div className="flex items-center gap-gutter-base">
                      <span className="inline-flex items-center gap-gutter-xs font-label text-label-md text-light-on-surface-variant">
                        <span className="w-2.5 h-0.5 bg-light-primary inline-block"></span>
                        Overall readiness
                      </span>
                      <span className="inline-flex items-center gap-gutter-xs font-label text-label-md text-light-on-surface-variant">
                        <span className="w-2.5 h-0.5 bg-light-secondary inline-block"></span>
                        Interview score
                      </span>
                    </div>
                  </div>
                  <div className="w-full overflow-hidden">
                    <svg viewBox="0 0 600 130" className="w-full h-32" role="img" aria-label="6-week readiness trajectory chart showing overall readiness rising from 58% to 74% and interview score rising from 52% to 66%">
                      <line x1="36" y1="20" x2="584" y2="20" stroke="#E6E9F0" strokeWidth="1"></line>
                      <line x1="36" y1="55" x2="584" y2="55" stroke="#E6E9F0" strokeWidth="1"></line>
                      <line x1="36" y1="90" x2="584" y2="90" stroke="#E6E9F0" strokeWidth="1"></line>
                      <text x="0" y="24" fill="#687386" fontFamily="Source Code Pro, monospace" fontSize="11">90%</text>
                      <text x="0" y="59" fill="#687386" fontFamily="Source Code Pro, monospace" fontSize="11">70%</text>
                      <text x="0" y="94" fill="#687386" fontFamily="Source Code Pro, monospace" fontSize="11">50%</text>
                      <polyline fill="none" stroke="#3D37CF" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" points="50,76 156,69 262,64 368,57 474,53 580,48"></polyline>
                      <circle cx="50" cy="76" r="3" fill="#3D37CF"></circle>
                      <circle cx="156" cy="69" r="3" fill="#3D37CF"></circle>
                      <circle cx="262" cy="64" r="3" fill="#3D37CF"></circle>
                      <circle cx="368" cy="57" r="3" fill="#3D37CF"></circle>
                      <circle cx="474" cy="53" r="3" fill="#3D37CF"></circle>
                      <circle cx="580" cy="48" r="3.5" fill="#3D37CF"></circle>
                      <polyline fill="none" stroke="#006A60" strokeWidth="2" strokeDasharray="4 3" strokeLinecap="round" strokeLinejoin="round" points="50,86 156,81 262,76 368,72 474,67 580,62"></polyline>
                      <circle cx="580" cy="62" r="3" fill="#006A60"></circle>
                      <text x="42" y="118" fill="#687386" fontFamily="Inter, sans-serif" fontSize="11">Wk 1</text>
                      <text x="148" y="118" fill="#687386" fontFamily="Inter, sans-serif" fontSize="11">Wk 2</text>
                      <text x="254" y="118" fill="#687386" fontFamily="Inter, sans-serif" fontSize="11">Wk 3</text>
                      <text x="360" y="118" fill="#687386" fontFamily="Inter, sans-serif" fontSize="11">Wk 4</text>
                      <text x="466" y="118" fill="#687386" fontFamily="Inter, sans-serif" fontSize="11">Wk 5</text>
                      <text x="568" y="118" fill="#172033" fontFamily="Inter, sans-serif" fontWeight="600" fontSize="11">Now</text>
                    </svg>
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'roadmap' && (
              <div role="tabpanel" className="flex flex-col gap-gutter-base">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md">
                  <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant">
                    <p className="font-label text-label-md text-light-outline">Completed</p>
                    <p className="font-headline text-headline-md text-light-on-surface tabular-nums">12 / 28</p>
                    <p className="font-body text-body-sm text-light-on-surface-variant">Milestones finished</p>
                  </div>
                  <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant">
                    <p className="font-label text-label-md text-light-outline">Active phase</p>
                    <p className="font-headline text-headline-md text-light-primary">Phase 2</p>
                    <p className="font-body text-body-sm text-light-on-surface-variant">Core technical skills</p>
                  </div>
                  <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant">
                    <p className="font-label text-label-md text-light-outline">Est. remaining</p>
                    <p className="font-headline text-headline-md text-light-on-surface tabular-nums">6 weeks</p>
                    <p className="font-body text-body-sm text-light-on-surface-variant">At 8 hrs/week pace</p>
                  </div>
                </div>
              </div>
            )}
          </section>

          {/* AI Recommendations */}
          <section className="bg-light-surface border border-light-outline-variant rounded-lg p-gutter-lg flex flex-col gap-gutter-base">
            <header className="flex flex-wrap items-center justify-between gap-gutter-sm">
              <div>
                <h2 className="font-title text-title-lg text-light-on-surface">AI recommendations</h2>
                <p className="font-body text-body-sm text-light-on-surface-variant">Prioritized actions based on your target role and recent evaluations</p>
              </div>
              <StatusBadge label="AI Generated" variant="ai-generated" />
            </header>

            <div className="divide-y divide-light-outline-variant border-t border-light-outline-variant">
              <div className="py-gutter-md flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
                <div className="flex items-start gap-gutter-md">
                  <span className="material-symbols-outlined text-[20px] text-light-primary mt-0.5 shrink-0" aria-hidden="true">code</span>
                  <div>
                    <p className="font-title text-title-sm text-light-on-surface">Improve Python problem-solving</p>
                    <p className="font-body text-body-sm text-light-on-surface-variant">Focus on graph traversal and dynamic programming sets for ML screenings.</p>
                  </div>
                </div>
                <Link to="/roadmap" className="inline-flex items-center gap-gutter-xs text-light-primary hover:underline shrink-0">
                  <span className="font-label text-label-md">Open track</span>
                  <span className="material-symbols-outlined text-[16px]" aria-hidden="true">arrow_forward</span>
                </Link>
              </div>

              <div className="py-gutter-md flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
                <div className="flex items-start gap-gutter-md">
                  <span className="material-symbols-outlined text-[20px] text-light-secondary mt-0.5 shrink-0" aria-hidden="true">construction</span>
                  <div>
                    <p className="font-title text-title-sm text-light-on-surface">Build MLOps pipeline project</p>
                    <p className="font-body text-body-sm text-light-on-surface-variant">Create an end-to-end ML pipeline with CI/CD, monitoring, and feature store.</p>
                  </div>
                </div>
                <Link to="/project-audit" className="inline-flex items-center gap-gutter-xs text-light-primary hover:underline shrink-0">
                  <span className="font-label text-label-md">Start project</span>
                  <span className="material-symbols-outlined text-[16px]" aria-hidden="true">arrow_forward</span>
                </Link>
              </div>

              <div className="py-gutter-md flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
                <div className="flex items-start gap-gutter-md">
                  <span className="material-symbols-outlined text-[20px] text-light-warning mt-0.5 shrink-0" aria-hidden="true">schedule</span>
                  <div>
                    <p className="font-title text-title-sm text-light-on-surface">Practice system design interviews</p>
                    <p className="font-body text-body-sm text-light-on-surface-variant">Schedule 2 mock interviews per week focusing on ML system design.</p>
                  </div>
                </div>
                <Link to="/interviews" className="inline-flex items-center gap-gutter-xs text-light-primary hover:underline shrink-0">
                  <span className="font-label text-label-md">Start interview</span>
                  <span className="material-symbols-outlined text-[16px]" aria-hidden="true">arrow_forward</span>
                </Link>
              </div>
            </div>
          </section>
        </div>

        {/* Right Sidebar Column (4 cols) */}
        <div className="lg:col-span-4 flex flex-col gap-gutter-lg">
          {/* Recent Interviews */}
          <section className="bg-light-surface border border-light-outline-variant rounded-lg p-gutter-lg flex flex-col gap-gutter-base">
            <header className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
              <div>
                <h2 className="font-title text-title-lg text-light-on-surface">Recent interviews</h2>
                <p className="font-body text-body-sm text-light-on-surface-variant">Your latest practice sessions</p>
              </div>
              <Link to="/interviews" className="inline-flex items-center gap-gutter-xs text-light-primary hover:underline shrink-0">
                <span className="font-label text-label-md">View all</span>
                <span className="material-symbols-outlined text-[16px]" aria-hidden="true">arrow_forward</span>
              </Link>
            </header>

            <div className="divide-y divide-light-outline-variant border-t border-light-outline-variant">
              {mockData.recentInterviews.map((interview) => (
                <div key={interview.interview_id} className="py-gutter-md flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
                  <div className="flex items-start gap-gutter-md">
                    <div className="w-9 h-9 rounded bg-light-primary-container text-light-on-primary-container flex items-center justify-center shrink-0">
                      <span className="material-symbols-outlined text-[18px]" aria-hidden="true">mic</span>
                    </div>
                    <div>
                      <p className="font-title text-title-sm text-light-on-surface">{interview.role}</p>
                      <p className="font-label text-label-md text-light-outline capitalize">{interview.interview_type.replace('_', ' ')} · {new Date(interview.created_at).toLocaleDateString()}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-gutter-md shrink-0">
                    <span className="font-mono text-mono-md text-light-on-surface tabular-nums">{interview.scorecard?.aggregate_score || 0}/10</span>
                    <Badge variant={interview.status === 'completed' ? 'success' : 'neutral'} size="sm">{interview.status}</Badge>
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* Upcoming Milestones */}
          <section className="bg-light-surface border border-light-outline-variant rounded-lg p-gutter-lg flex flex-col gap-gutter-base">
            <header className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
              <div>
                <h2 className="font-title text-title-lg text-light-on-surface">Upcoming milestones</h2>
                <p className="font-body text-body-sm text-light-on-surface-variant">Next steps in your roadmap</p>
              </div>
              <Link to="/roadmap" className="inline-flex items-center gap-gutter-xs text-light-primary hover:underline shrink-0">
                <span className="font-label text-label-md">View roadmap</span>
                <span className="material-symbols-outlined text-[16px]" aria-hidden="true">arrow_forward</span>
              </Link>
            </header>

            <div className="space-y-gutter-md">
              {mockData.roadmap.milestones.map((milestone, i) => (
                <div key={i} className="flex items-start gap-gutter-md p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant">
                  <div className="w-8 h-8 rounded-full bg-light-primary-container text-light-on-primary-container flex items-center justify-center shrink-0 font-mono text-mono-sm">
                    {milestone.week}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="font-title text-title-sm text-light-on-surface">{milestone.title}</p>
                    <p className="font-body text-body-sm text-light-on-surface-variant">{milestone.outcome}</p>
                  </div>
                  <Badge variant="neutral" size="sm">Week {milestone.week}</Badge>
                </div>
              ))}
            </div>
          </section>

          {/* Quick Stats */}
          <section className="bg-light-surface border border-light-outline-variant rounded-lg p-gutter-lg flex flex-col gap-gutter-base">
            <h2 className="font-title text-title-lg text-light-on-surface">Quick stats</h2>
            <div className="grid grid-cols-2 gap-gutter-md">
              <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant text-center">
                <p className="font-headline text-headline-lg text-light-primary tabular-nums">74%</p>
                <p className="font-label text-label-sm text-light-outline">Career Match</p>
              </div>
              <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant text-center">
                <p className="font-headline text-headline-lg text-light-secondary tabular-nums">12</p>
                <p className="font-label text-label-sm text-light-outline">Skills Tracked</p>
              </div>
              <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant text-center">
                <p className="font-headline text-headline-lg text-light-on-surface tabular-nums">2</p>
                <p className="font-label text-label-sm text-light-outline">Interviews Done</p>
              </div>
              <div className="p-gutter-base rounded bg-light-surface-container-low border border-light-outline-variant text-center">
                <p className="font-headline text-headline-lg text-light-warning tabular-nums">6</p>
                <p className="font-label text-label-sm text-light-outline">Weeks Remaining</p>
              </div>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}