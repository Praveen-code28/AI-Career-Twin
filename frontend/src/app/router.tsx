/**
 * Application Router
 * Defines all routes for the CareerTwin AI frontend
 */

import { createBrowserRouter, Outlet, Navigate } from 'react-router-dom';
import { AppShell, PublicLayout, EmptyLayout } from '../components/layout/AppShell';
import { useAuth, AuthProvider } from '../hooks/useAuth';

// Lazy load page components for code splitting
const LandingPage = React.lazy(() => import('../features/auth/pages/LandingPage').then(m => ({ default: m.LandingPage })));
const SignInPage = React.lazy(() => import('../features/auth/pages/SignInPage').then(m => ({ default: m.SignInPage })));
const SignUpPage = React.lazy(() => import('../features/auth/pages/SignUpPage').then(m => ({ default: m.SignUpPage })));
const ForgotPasswordPage = React.lazy(() => import('../features/auth/pages/ForgotPasswordPage').then(m => ({ default: m.ForgotPasswordPage })));

// Onboarding pages
const CareerGoalsPage = React.lazy(() => import('../features/onboarding/pages/CareerGoalsPage').then(m => ({ default: m.CareerGoalsPage })));
const ProfessionalProfilePage = React.lazy(() => import('../features/onboarding/pages/ProfessionalProfilePage').then(m => ({ default: m.ProfessionalProfilePage })));
const ResumeImportPage = React.lazy(() => import('../features/onboarding/pages/ResumeImportPage').then(m => ({ default: m.ResumeImportPage })));
const ProfileReviewPage = React.lazy(() => import('../features/onboarding/pages/ProfileReviewPage').then(m => ({ default: m.ProfileReviewPage })));

// Main app pages
const DashboardPage = React.lazy(() => import('../features/dashboard/pages/DashboardPage').then(m => ({ default: m.DashboardPage })));
const CareerTwinPage = React.lazy(() => import('../features/career-twin/pages/CareerTwinPage').then(m => ({ default: m.CareerTwinPage })));
const ResumeIntelligencePage = React.lazy(() => import('../features/resume/pages/ResumeIntelligencePage').then(m => ({ default: m.ResumeIntelligencePage })));
const ResumeAnalysisPage = React.lazy(() => import('../features/resume/pages/ResumeAnalysisPage').then(m => ({ default: m.ResumeAnalysisPage })));
const ATSJobMatchPage = React.lazy(() => import('../features/ats/pages/ATSJobMatchPage').then(m => ({ default: m.ATSJobMatchPage })));
const FutureSkillsPage = React.lazy(() => import('../features/future-skills/pages/FutureSkillsPage').then(m => ({ default: m.FutureSkillsPage })));
const CompanyMatchPage = React.lazy(() => import('../features/company-research/pages/CompanyMatchPage').then(m => ({ default: m.CompanyMatchPage })));
const ProjectAuditPage = React.lazy(() => import('../features/project-audit/pages/ProjectAuditPage').then(m => ({ default: m.ProjectAuditPage })));

// Interview pages
const InterviewStudioPage = React.lazy(() => import('../features/interviews/pages/InterviewStudioPage').then(m => ({ default: m.InterviewStudioPage })));
const InterviewConfigPage = React.lazy(() => import('../features/interviews/pages/InterviewConfigPage').then(m => ({ default: m.InterviewConfigPage })));
const LiveInterviewPage = React.lazy(() => import('../features/interviews/pages/LiveInterviewPage').then(m => ({ default: m.LiveInterviewPage })));
const InterviewResultsPage = React.lazy(() => import('../features/interviews/pages/InterviewResultsPage').then(m => ({ default: m.InterviewResultsPage })));

// Career development pages
const CareerRoadmapPage = React.lazy(() => import('../features/roadmap/pages/CareerRoadmapPage').then(m => ({ default: m.CareerRoadmapPage })));
const ReportLibraryPage = React.lazy(() => import('../features/reports/pages/ReportLibraryPage').then(m => ({ default: m.ReportLibraryPage })));
const CareerReportDetailPage = React.lazy(() => import('../features/reports/pages/CareerReportDetailPage').then(m => ({ default: m.CareerReportDetailPage })));

// Settings pages
const UserProfileSettingsPage = React.lazy(() => import('../features/settings/pages/UserProfileSettingsPage').then(m => ({ default: m.UserProfileSettingsPage })));
const PrivacyDataSettingsPage = React.lazy(() => import('../features/settings/pages/PrivacyDataSettingsPage').then(m => ({ default: m.PrivacyDataSettingsPage })));
const GeneralSettingsPage = React.lazy(() => import('../features/settings/pages/GeneralSettingsPage').then(m => ({ default: m.GeneralSettingsPage })));

// Error pages
const NotFoundPage = React.lazy(() => import('../features/auth/pages/NotFoundPage').then(m => ({ default: m.NotFoundPage })));

// Import React for lazy
import React from 'react';

// ============================================
// Protected Route Wrapper
// ============================================

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/sign-in" replace />;
  }

  return <>{children}</>;
}

// ============================================
// Route Configuration
// ============================================

export const router = createBrowserRouter([
  {
    path: '/',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <PublicLayout>
            <LandingPage />
          </PublicLayout>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/sign-in',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <PublicLayout>
            <SignInPage />
          </PublicLayout>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/sign-up',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <PublicLayout>
            <SignUpPage />
          </PublicLayout>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/forgot-password',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <PublicLayout>
            <ForgotPasswordPage />
          </PublicLayout>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/onboarding/*',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <Outlet />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
    children: [
      { index: true, element: <Navigate to="/onboarding/career-goals" replace /> },
      { path: 'career-goals', element: <CareerGoalsPage /> },
      { path: 'professional-profile', element: <ProfessionalProfilePage /> },
      { path: 'resume-import', element: <ResumeImportPage /> },
      { path: 'profile-review', element: <ProfileReviewPage /> },
    ],
  },
  {
    path: '/dashboard',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <DashboardPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/career-twin',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <CareerTwinPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/resume-intelligence',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <ResumeIntelligencePage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/resume-analysis/:resumeId?',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <ResumeAnalysisPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/ats-match',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <ATSJobMatchPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/future-skills',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <FutureSkillsPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/company-match',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <CompanyMatchPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/project-audit',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <ProjectAuditPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/interviews',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <InterviewStudioPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/interviews/configure',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <InterviewConfigPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/interviews/:interviewId',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <LiveInterviewPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/interviews/:interviewId/results',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <InterviewResultsPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/roadmap',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <CareerRoadmapPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/reports',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <ReportLibraryPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/reports/:reportId',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <CareerReportDetailPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/settings',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <UserProfileSettingsPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/settings/profile',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <UserProfileSettingsPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/settings/privacy',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <PrivacyDataSettingsPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '/settings/general',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <ProtectedRoute>
            <AppShell>
              <GeneralSettingsPage />
            </AppShell>
          </ProtectedRoute>
        </React.Suspense>
      </AuthProvider>
    ),
  },
  {
    path: '*',
    element: (
      <AuthProvider>
        <React.Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-8 w-8 border-2 border-light-primary border-t-transparent" /></div>}>
          <EmptyLayout>
            <NotFoundPage />
          </EmptyLayout>
        </React.Suspense>
      </AuthProvider>
    ),
  },
]);