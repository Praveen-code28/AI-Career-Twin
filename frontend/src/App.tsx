/**
 * Main App Component
 * Entry point for the CareerTwin AI frontend application
 */

import { RouterProvider } from 'react-router-dom';
import { router } from './app/router';
import { Toaster } from './components/feedback/Toaster';

function App() {
  return (
    <>
      <RouterProvider router={router} />
      <Toaster />
    </>
  );
}

export default App;