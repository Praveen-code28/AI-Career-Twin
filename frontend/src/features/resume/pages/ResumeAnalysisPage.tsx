/**
 * Resume Analysis Page - Placeholder
 */

import { useParams } from 'react-router-dom';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Badge } from '../../../components/common/Badge';

export function ResumeAnalysisPage() {
  const { resumeId } = useParams();

  return (
    <div className="w-full max-w-4xl mx-auto">
      <div className="mb-gutter-xl flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-sm">
        <h1 className="font-headline text-headline-lg text-light-on-surface">Resume Analysis</h1>
        <div className="flex items-center gap-gutter-sm">
          <Badge variant="primary" size="sm">{resumeId || 'Latest'}</Badge>
        </div>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader title="Analysis Results" subtitle="Detailed breakdown of your resume analysis" />
        <CardContent>
          <div className="text-center py-gutter-xl">
            <div className="w-24 h-24 mx-auto mb-gutter-lg rounded-full bg-light-primary-container flex items-center justify-center">
              <span className="material-symbols-outlined text-[48px] text-light-primary">analytics</span>
            </div>
            <h3 className="font-headline text-headline-md text-light-on-surface">Analysis Not Available</h3>
            <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-sm max-w-md mx-auto">
              Upload a resume in Resume Intelligence to see detailed analysis results here.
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