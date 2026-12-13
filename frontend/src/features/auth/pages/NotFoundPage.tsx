/**
 * Not Found Page
 */

import { Link } from 'react-router-dom';
import { Button } from '../../../components/common/Button';

export function NotFoundPage() {
  return (
    <div className="min-h-screen flex items-center justify-center p-gutter-base lg:p-gutter-lg">
      <div className="text-center">
        <h1 className="font-display text-display-lg-mobile lg:text-display-lg text-light-on-surface">404</h1>
        <p className="font-headline text-headline-lg text-light-on-surface mt-gutter-base">Page not found</p>
        <p className="font-body text-body-lg text-light-on-surface-variant mt-gutter-sm max-w-md mx-auto">
          The page you're looking for doesn't exist or has been moved.
        </p>
        <div className="mt-gutter-xl flex flex-col sm:flex-row items-center justify-center gap-gutter-md">
          <Link to="/dashboard">
            <Button size="lg">Go to Dashboard</Button>
          </Link>
          <Link to="/">
            <Button variant="secondary" size="lg">Go to Home</Button>
          </Link>
        </div>
      </div>
    </div>
  );
}