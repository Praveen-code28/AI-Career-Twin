/**
 * Resume Intelligence Page
 * Upload and parse resumes locally with explainable ATS scoring and skill extraction.
 */

import { useState, useRef } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader } from '../../../components/common/Card';
import { Button } from '../../../components/common/Button';
import { Input } from '../../../components/common/Input';
import { Badge, StatusBadge } from '../../../components/common/Badge';
import { ProgressBar } from '../../../components/common/Progress';
import { useToast } from '../../../components/feedback/Toaster';
import { useSessionContext } from '../../../hooks/useSessionContext';
import { api } from '../../../services/api/client';
import type { UploadResumeResponse } from '../../../types/api';

const MAX_BYTES = 8 * 1024 * 1024;
const ALLOWED_EXTENSIONS = /\.(pdf|docx|txt|md|markdown)$/i;

export function ResumeIntelligencePage() {
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { sessionId, setSessionId, targetRole: defaultRole } = useSessionContext();
  const { success: toastSuccess, error: toastError } = useToast();

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [targetRole, setTargetRole] = useState(defaultRole || '');
  const [allowCloud, setAllowCloud] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadResumeResponse | null>(null);

  const handleFilePick = (file: File | undefined) => {
    if (!file) return;
    if (!ALLOWED_EXTENSIONS.test(file.name)) {
      const msg = 'Supported formats: PDF, DOCX, TXT, or Markdown (.md).';
      setError(msg);
      toastError('Unsupported file', msg);
      return;
    }
    if (file.size > MAX_BYTES) {
      const msg = 'File exceeds the 8 MB maximum upload limit.';
      setError(msg);
      toastError('File too large', msg);
      return;
    }
    setError(null);
    setSelectedFile(file);
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      fileInputRef.current?.click();
      return;
    }
    setIsUploading(true);
    setError(null);
    try {
      const res = await api.resume.upload(selectedFile, {
        target_role: targetRole.trim() || defaultRole || undefined,
        session_id: sessionId,
        allow_cloud: allowCloud,
      });
      setSessionId(res.session_id);
      setResult(res);
      toastSuccess('Resume analyzed', `ATS score: ${Math.round(res.analysis.ats.overall)}/100`);
    } catch (err: unknown) {
      const message = (err as { message?: string })?.message || 'Failed to upload and analyze resume.';
      setError(message);
      toastError('Upload failed', message);
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="w-full max-w-5xl mx-auto space-y-gutter-lg">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-gutter-md">
        <div>
          <h1 className="font-headline text-headline-lg text-light-on-surface">Resume Intelligence</h1>
          <p className="font-body text-body-md text-light-on-surface-variant mt-gutter-xs">
            Upload your resume for deterministic ATS scoring, structured parsing, and skill extraction.
          </p>
        </div>
        <div className="flex gap-gutter-sm">
          <Link to="/ats-match">
            <Button variant="secondary" size="sm">ATS Job Match</Button>
          </Link>
          {result && (
            <Button
              variant="primary"
              size="sm"
              onClick={() => navigate(`/resume-analysis/${result.resume_id}`, { state: { uploadResult: result } })}
            >
              Full Breakdown
            </Button>
          )}
        </div>
      </div>

      <Card variant="elevated" padding="lg">
        <CardHeader
          title="Upload Resume"
          subtitle="PDF, DOCX, TXT, or Markdown up to 8 MB"
          badge={<StatusBadge label={allowCloud ? 'Hybrid Allowed' : 'Local Processing'} variant={allowCloud ? 'warning' : 'verified'} />}
        />
        <CardContent className="space-y-gutter-lg">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
            <Input
              label="Target Role (optional)"
              placeholder="e.g., Senior Backend Engineer"
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
            />
            <div className="flex items-end pb-gutter-xs">
              <label className="inline-flex items-center gap-gutter-sm cursor-pointer">
                <input
                  type="checkbox"
                  checked={allowCloud}
                  onChange={(e) => setAllowCloud(e.target.checked)}
                  className="w-4 h-4 rounded border-light-outline-variant text-light-primary focus:ring-light-primary"
                />
                <span className="font-body text-body-sm text-light-on-surface">
                  Allow redacted cloud fallback if local model is unavailable
                </span>
              </label>
            </div>
          </div>

          <div
            onClick={() => fileInputRef.current?.click()}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              handleFilePick(e.dataTransfer.files?.[0]);
            }}
            className="border-2 border-dashed border-light-outline-variant rounded-lg p-gutter-xl text-center cursor-pointer hover:border-light-primary transition-state"
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.txt,.md,.markdown"
              className="hidden"
              onChange={(e) => handleFilePick(e.target.files?.[0])}
            />
            <div className="w-16 h-16 mx-auto mb-gutter-md rounded-full bg-light-primary-container flex items-center justify-center">
              <span className="material-symbols-outlined text-[32px] text-light-primary">upload_file</span>
            </div>
            <h3 className="font-headline text-title-md text-light-on-surface">
              {selectedFile ? selectedFile.name : 'Click or drag & drop your resume'}
            </h3>
            <p className="font-body text-body-sm text-light-on-surface-variant mt-gutter-xs">
              {selectedFile
                ? `${(selectedFile.size / 1024).toFixed(1)} KB ready for analysis`
                : 'Supports PDF, DOCX, TXT, and Markdown files'}
            </p>
          </div>

          {error && (
            <div className="p-gutter-md rounded bg-light-error-container text-light-on-error-container text-body-sm">
              {error}
            </div>
          )}

          <div className="flex flex-wrap gap-gutter-md">
            <Button variant="with-icon" size="lg" onClick={handleUpload} loading={isUploading}>
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">analytics</span>
              {selectedFile ? 'Analyze Resume' : 'Select Resume File'}
            </Button>
            {selectedFile && (
              <Button
                variant="secondary"
                size="lg"
                onClick={() => {
                  setSelectedFile(null);
                  setError(null);
                }}
                disabled={isUploading}
              >
                Clear
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      {result && (
        <Card variant="elevated" padding="lg">
          <CardHeader
            title={result.analysis.resume.candidate_name || 'Parsed Resume Summary'}
            subtitle={result.analysis.resume.headline || `Resume ID: ${result.resume_id}`}
            badge={<Badge variant="primary">ATS {Math.round(result.analysis.ats.overall)}/100</Badge>}
          />
          <CardContent className="space-y-gutter-lg">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg">
              <div className="space-y-gutter-sm">
                <div className="flex justify-between text-body-sm">
                  <span className="text-light-on-surface-variant">Overall ATS Score</span>
                  <span className="font-semibold text-light-on-surface">{Math.round(result.analysis.ats.overall)}%</span>
                </div>
                <ProgressBar value={result.analysis.ats.overall} />
              </div>
              <div className="space-y-gutter-sm">
                <div className="flex justify-between text-body-sm">
                  <span className="text-light-on-surface-variant">Keyword Coverage</span>
                  <span className="font-semibold text-light-on-surface">{Math.round(result.analysis.ats.keyword_coverage)}%</span>
                </div>
                <ProgressBar value={result.analysis.ats.keyword_coverage} />
              </div>
            </div>

            <div>
              <h4 className="font-headline text-title-sm text-light-on-surface mb-gutter-sm">
                Extracted Skills ({result.analysis.skills.total})
              </h4>
              <div className="flex flex-wrap gap-gutter-xs">
                {result.analysis.resume.skills.slice(0, 24).map((skill) => (
                  <Badge key={skill.name} variant="secondary">{skill.name}</Badge>
                ))}
              </div>
            </div>

            {result.analysis.ats.recommendations.length > 0 && (
              <div>
                <h4 className="font-headline text-title-sm text-light-on-surface mb-gutter-sm">Top Recommendations</h4>
                <ul className="list-disc pl-5 space-y-1 text-body-sm text-light-on-surface-variant">
                  {result.analysis.ats.recommendations.map((rec, i) => (
                    <li key={i}>{rec}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="flex flex-wrap gap-gutter-md pt-gutter-md border-t border-light-outline-variant">
              <Button
                variant="primary"
                onClick={() => navigate(`/resume-analysis/${result.resume_id}`, { state: { uploadResult: result } })}
              >
                View Full Breakdown
              </Button>
              <Link to="/career-twin">
                <Button variant="secondary">Build Career Twin</Button>
              </Link>
              <Link to="/ats-match">
                <Button variant="secondary">Match Against Job Description</Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
