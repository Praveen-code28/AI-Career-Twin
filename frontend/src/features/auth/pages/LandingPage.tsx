/**
 * Landing Page
 * Based on the CareerTwin AI Stitch design
 */

import { Link } from 'react-router-dom';
import { Button } from '../../../components/common/Button';
import { Card, CardContent } from '../../../components/common/Card';
import { Badge } from '../../../components/common/Badge';

export function LandingPage() {
  return (
    <div className="min-h-screen bg-light-background">
      {/* Top Marketing Navigation */}
      <header className="bg-light-surface border-b border-light-outline-variant sticky top-0 z-20">
        <div className="max-w-7xl mx-auto h-16 px-gutter-base lg:px-gutter-lg flex items-center justify-between gap-gutter-base">
          <Link to="/" className="flex items-center gap-gutter-sm">
            <div className="w-7 h-7 rounded bg-light-primary text-light-on-primary flex items-center justify-center shrink-0">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                <rect x="2" y="2" width="5" height="12" rx="1.5" stroke="currentColor" strokeWidth="1.5" />
                <rect x="9" y="2" width="5" height="12" rx="1.5" stroke="currentColor" strokeWidth="1.5" strokeOpacity="0.6" />
              </svg>
            </div>
            <span className="font-title text-title-md text-light-on-surface">CareerTwin AI</span>
          </Link>

          <nav aria-label="Primary" className="hidden md:flex items-center gap-gutter-lg">
            <a href="#product" className="font-label text-label-lg text-light-on-surface-variant hover:text-light-on-surface">Product</a>
            <a href="#features" className="font-label text-label-lg text-light-on-surface-variant hover:text-light-on-surface">Features</a>
            <a href="#how-it-works" className="font-label text-label-lg text-light-on-surface-variant hover:text-light-on-surface">How it works</a>
            <a href="#faq" className="font-label text-label-lg text-light-on-surface-variant hover:text-light-on-surface">FAQ</a>
          </nav>

          <div className="flex items-center gap-gutter-sm">
            <Link to="/sign-in" className="font-label text-label-lg text-light-on-surface-variant hover:text-light-on-surface px-gutter-md py-gutter-sm">Sign in</Link>
            <Link to="/sign-up" className="inline-flex items-center justify-center px-gutter-base py-gutter-sm rounded bg-light-primary text-light-on-primary hover:opacity-95 whitespace-nowrap font-label text-label-lg">
              Get started
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* Hero Section */}
        <section id="product" className="max-w-7xl mx-auto px-gutter-base lg:px-gutter-lg py-gutter-xl lg:py-16 grid grid-cols-1 lg:grid-cols-12 gap-gutter-xl items-center">
          <div className="lg:col-span-6 flex flex-col gap-gutter-base">
            <span className="self-start inline-flex items-center gap-gutter-xs px-gutter-sm py-gutter-xs rounded-sm bg-light-primary-container text-light-on-primary-container font-label text-label-md">
              Personal Career Intelligence Platform
            </span>
            <h1 className="font-display text-display-lg-mobile lg:text-display-lg text-light-on-surface text-balance">
              Your Career. Understood. Engineered. Elevated.
            </h1>
            <p className="font-body text-body-lg text-light-on-surface-variant text-pretty max-w-prose">
              Build your AI career twin. Discover your skill gaps, prepare for interviews, and create a smarter path to your future.
            </p>
            <div className="flex flex-wrap items-center gap-gutter-md pt-gutter-xs">
              <Link to="/sign-up">
                <Button size="lg" className="gap-gutter-sm">
                  <span className="material-symbols-outlined text-[20px]" aria-hidden="true">psychology</span>
                  Build My Career Twin
                </Button>
              </Link>
              <Link to="/dashboard">
                <Button variant="secondary" size="lg" className="gap-gutter-sm">
                  <span className="material-symbols-outlined text-[20px]" aria-hidden="true">explore</span>
                  Explore the Platform
                </Button>
              </Link>
            </div>
          </div>

          {/* Miniature CareerTwin Dashboard Composition */}
          <div className="lg:col-span-6">
            <Card variant="elevated" padding="lg">
              <div className="flex items-center justify-between pb-gutter-sm border-b border-light-outline-variant">
                <div className="flex items-center gap-gutter-sm">
                  <div className="w-8 h-8 rounded-full bg-light-primary-container text-light-on-primary-container flex items-center justify-center font-label text-label-md">AM</div>
                  <div>
                    <p className="font-title text-title-sm text-light-on-surface">Sample Twin · Alex Morgan</p>
                    <p className="font-label text-label-md text-light-outline">Target: Machine Learning Engineer</p>
                  </div>
                </div>
                <Badge variant="success" size="sm" className="tabular-nums">84% Complete</Badge>
              </div>

              <div className="grid grid-cols-3 gap-gutter-sm">
                <div className="p-gutter-md rounded bg-light-surface-container-low border border-light-outline-variant">
                  <p className="font-label text-label-md text-light-outline">Skill alignment</p>
                  <p className="font-headline text-headline-md text-light-secondary tabular-nums">74%</p>
                </div>
                <div className="p-gutter-md rounded bg-light-surface-container-low border border-light-outline-variant">
                  <p className="font-label text-label-md text-light-outline">Resume clarity</p>
                  <p className="font-headline text-headline-md text-light-primary tabular-nums">78%</p>
                </div>
                <div className="p-gutter-md rounded bg-light-surface-container-low border border-light-outline-variant">
                  <p className="font-label text-label-md text-light-outline">Interview score</p>
                  <p className="font-headline text-headline-md text-light-warning tabular-nums">66%</p>
                </div>
              </div>

              <div className="p-gutter-md rounded bg-light-surface-container-low border border-light-outline-variant flex flex-col gap-gutter-xs">
                <span className="font-label text-label-md text-light-primary">Next recommended milestone</span>
                <p className="font-title text-title-sm text-light-on-surface">ML System Design: Feature Store &amp; Validation</p>
                <p className="font-body text-body-sm text-light-on-surface-variant">Closes critical gap for entry-level ML Engineer roles.</p>
              </div>
            </Card>
          </div>
        </section>

        {/* How CareerTwin Works */}
        <section id="how-it-works" className="bg-light-surface border-y border-light-outline-variant py-gutter-xl lg:py-16">
          <div className="max-w-7xl mx-auto px-gutter-base lg:px-gutter-lg flex flex-col gap-gutter-lg">
            <div className="max-w-2xl">
              <h2 className="font-headline text-headline-lg text-light-on-surface">How CareerTwin works</h2>
              <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Four structured steps from scattered resume files to an engineered career plan.</p>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-gutter-base">
              <Card variant="elevated" padding="lg">
                <span className="material-symbols-outlined text-[22px] text-light-primary" aria-hidden="true">upload_file</span>
                <h3 className="font-title text-title-md text-light-on-surface mt-gutter-sm">1. Import your background</h3>
                <p className="font-body text-body-sm text-light-on-surface-variant mt-gutter-xs">Upload a resume with explicit consent or build your education and project profile manually.</p>
              </Card>
              <Card variant="elevated" padding="lg">
                <span className="material-symbols-outlined text-[22px] text-light-secondary" aria-hidden="true">badge</span>
                <h3 className="font-title text-title-md text-light-on-surface mt-gutter-sm">2. Construct your Twin</h3>
                <p className="font-body text-body-sm text-light-on-surface-variant mt-gutter-xs">Review verified skills, project evidence, and target roles in one structured identity.</p>
              </Card>
              <Card variant="elevated" padding="lg">
                <span className="material-symbols-outlined text-[22px] text-light-primary" aria-hidden="true">troubleshoot</span>
                <h3 className="font-title text-title-md text-light-on-surface mt-gutter-sm">3. Audit gaps &amp; projects</h3>
                <p className="font-body text-body-sm text-light-on-surface-variant mt-gutter-xs">Run ATS job comparisons, technical project audits, and role-specific skill matrices.</p>
              </Card>
              <Card variant="elevated" padding="lg">
                <span className="material-symbols-outlined text-[22px] text-light-secondary" aria-hidden="true">mic</span>
                <h3 className="font-title text-title-md text-light-on-surface mt-gutter-sm">4. Practice &amp; execute</h3>
                <p className="font-body text-body-sm text-light-on-surface-variant mt-gutter-xs">Simulate technical, behavioral, and system design interviews and follow your roadmap.</p>
              </Card>
            </div>
          </div>
        </section>

        {/* Core Feature Showcases */}
        <section id="features" className="max-w-7xl mx-auto px-gutter-base lg:px-gutter-lg py-gutter-xl lg:py-16 flex flex-col gap-gutter-xl">
          <div className="max-w-2xl">
            <h2 className="font-headline text-headline-lg text-light-on-surface">Built for every stage of career preparation</h2>
            <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">From students preparing for first roles to engineers targeting senior transitions.</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg">
            <Card variant="elevated" padding="lg">
              <span className="font-label text-label-md text-light-primary">Resume Intelligence &amp; ATS Match</span>
              <h3 className="font-headline text-headline-sm text-light-on-surface mt-gutter-sm">Side-by-side bullet &amp; keyword clarity</h3>
              <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Understand structural gaps, missing metrics, and truthful keyword alignment against real job descriptions—without misleading guarantees.</p>
            </Card>
            <Card variant="elevated" padding="lg">
              <span className="font-label text-label-md text-light-secondary">Interview Studio</span>
              <h3 className="font-headline text-headline-sm text-light-on-surface mt-gutter-sm">Focused HR, Technical, System Design &amp; Adversarial rooms</h3>
              <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Practice in a distraction-free interview room and receive STAR framework, architecture trade-off, and reasoning feedback.</p>
            </Card>
            <Card variant="elevated" padding="lg">
              <span className="font-label text-label-md text-light-primary">Project Audit &amp; Company Research</span>
              <h3 className="font-headline text-headline-sm text-light-on-surface mt-gutter-sm">Evidence-backed engineering readiness</h3>
              <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Evaluate code organization, testing, and ML validation methodology while researching target companies with cited sources.</p>
            </Card>
            <Card variant="elevated" padding="lg">
              <span className="font-label text-label-md text-light-secondary">Personalized Career Roadmap</span>
              <h3 className="font-headline text-headline-sm text-light-on-surface mt-gutter-sm">Phased milestones from foundations to offer</h3>
              <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Turn every skill gap and interview weakness into tracked milestones with clear completion criteria and resources.</p>
            </Card>
          </div>
        </section>

        {/* FAQ */}
        <section id="faq" className="bg-light-surface border-t border-light-outline-variant py-gutter-xl lg:py-16">
          <div className="max-w-4xl mx-auto px-gutter-base lg:px-gutter-lg flex flex-col gap-gutter-lg">
            <h2 className="font-headline text-headline-lg text-light-on-surface">Frequently asked questions</h2>
            <div className="divide-y divide-light-outline-variant border-y border-light-outline-variant">
              <div className="py-gutter-base">
                <h3 className="font-title text-title-md text-light-on-surface">How does CareerTwin AI handle my resume data?</h3>
                <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Cloud parsing only runs after your explicit consent. You can review, edit, export, or delete your saved career data anytime.</p>
              </div>
              <div className="py-gutter-base">
                <h3 className="font-title text-title-md text-light-on-surface">Does ATS Job Match guarantee I will pass a recruiter screen?</h3>
                <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">No. CareerTwin AI highlights truthful skill and keyword alignment to improve clarity, never implying guaranteed ATS outcomes.</p>
              </div>
              <div className="py-gutter-base">
                <h3 className="font-title text-title-md text-light-on-surface">Who is CareerTwin AI designed for?</h3>
                <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">College students, fresh graduates, early-career engineers, experienced professionals, and career switchers preparing for technical roles.</p>
              </div>
            </div>

            {/* Final CTA */}
            <div className="p-gutter-xl rounded-xl bg-light-surface-container-low border border-light-outline-variant flex flex-col sm:flex-row sm:items-center justify-between gap-gutter-base">
              <div>
                <h2 className="font-headline text-headline-md text-light-on-surface">Ready to build your Career Twin?</h2>
                <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Set up your profile in minutes and see where you stand.</p>
              </div>
              <Link to="/sign-up">
                <Button size="lg">Build My Career Twin</Button>
              </Link>
            </div>
          </div>
        </section>
      </main>

      <footer className="bg-light-surface border-t border-light-outline-variant py-gutter-lg">
        <div className="max-w-7xl mx-auto px-gutter-base lg:px-gutter-lg flex flex-wrap items-center justify-between gap-gutter-base text-light-outline">
          <span className="font-title text-title-sm text-light-on-surface">CareerTwin AI</span>
          <div className="flex items-center gap-gutter-lg font-label text-label-md">
            <a href="/sign-in" className="hover:text-light-on-surface">Sign in</a>
            <a href="/sign-up" className="hover:text-light-on-surface">Create account</a>
            <a href="/settings/privacy" className="hover:text-light-on-surface">Privacy &amp; Data</a>
          </div>
        </div>
      </footer>
    </div>
  );
}