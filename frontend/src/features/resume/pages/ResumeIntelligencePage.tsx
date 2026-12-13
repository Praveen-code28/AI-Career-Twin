/**
 * Resume Intelligence Page - Placeholder
 */

import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { StatusBadge } from '../../../components/common/Badge';

export function ResumeIntelligencePage() {
  return (
    <div className="w-full max-w-4xl mx-auto">
      <div className="mb-gutter-xl">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Resume Intelligence</h1>
        <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">Upload and analyze your resume with AI-powered insights</p>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Resume Analysis"
          subtitle="Upload a resume to get ATS scoring, skill extraction, and improvement recommendations"
          badge={<StatusBadge label="Local Processing" variant="verified" />}
        />
        <CardContent>
          <div className="text-center py-gutter-xl">
            <div className="w-24 h-24 mx-auto mb-gutter-lg rounded-full bg-light-primary-container flex items-center justify-center">
              <span className="material-symbols-outlined text-[48px] text-light-primary">description</span>
            </div>
            <h3 className="font-headline text-headline-md text-light-on-surface">No Resume Uploaded</h3>
            <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm max-w-md mx-auto">
              Upload your resume (PDF, DOCX, TXT, or Markdown) to get started with AI-powered analysis.
            </p>
            <Button variant="with-icon" size="lg" className="mt-gutter-lg">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">upload_file</span>
              Upload Resume
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}