/**
 * Error Page
 */

import { Link } from 'react-router-dom';
import { Button } from '../../../components/common/Button';

interface ErrorPageProps {
  error?: Error;
  resetErrorBoundary?: () => void;
}

export function ErrorPage({ error, resetErrorBoundary }: ErrorPageProps) {
  return (
    <div className="min-h-screen flex items-center justify-center p-gutter-base lg:p-gutter-lg">
      <div className="text-center">
        <div className="w-16 h-16 mx-auto mb-gutter-lg rounded-full bg-light-error-container flex items-center justify-center">
          <span className="material-symbols-outlined text-[32px] text-light-error">error</span>
        </div>
        <h1 className="font-headline text-headline-lg text-light-on-surface">Something went wrong</h1>
        <p className="font-body text-body-lg text-light-on-surface-variant mt-gutter-sm max-w-md mx-auto">
          An unexpected error occurred. Our team has been notified.
        </p>
        {error && (
          <details className="mt-gutter-lg text-left max-w-md mx-auto p-gutter-base bg-light-surface-container-low border border-light-outline-variant rounded-lg">
            <summary className="font-label text-label-md text-light-on-surface cursor-pointer">Error details</summary>
            <pre className="mt-gutter-sm font-mono text-mono-sm text-light-on-surface-variant overflow-auto max-h-48">{error.message}</pre>
          </details>
        )}
        <div className="mt-gutter-xl flex flex-col sm:flex-row items-center justify-center gap-gutter-md">
          <Button size="lg" onClick={() => resetErrorBoundary?.()}>Try again</Button>
          <Link to="/">
            <Button variant="secondary" size="lg">Go to Home</Button>
          </Link>
        </div>
      </div>
    </div>
  );
}