import { createBrowserRouter, RouterProvider } from 'react-router';
import { AppData } from '@/auth/AuthContext';
import { SignedIn } from '@/auth/SignedIn';
import { Layout } from '@/components/Layout';
import { ForgotPasswordPage } from '@/pages/auth/ForgotPasswordPage';
import { LoginPage } from '@/pages/auth/LoginPage';
import { ResetPasswordPage } from '@/pages/auth/ResetPasswordPage';
import { SignupPage } from '@/pages/auth/SignupPage';
import { CrashPage } from '@/pages/CrashPage';
import { FeedPage } from '@/pages/feed/FeedPage';
import { HomePage } from '@/pages/home/HomePage';
import { NewProjectPage } from '@/pages/projects/NewProjectPage';
import { NotFoundPage } from '@/pages/NotFoundPage';
import { NotificationsPage } from '@/pages/NotificationsPage';
import { PersonPage } from '@/pages/people/PersonPage';
import { PrivacyPage } from '@/pages/legal/PrivacyPage';
import { ProfilePage } from '@/pages/profile/ProfilePage';
import { ProjectPage } from '@/pages/projects/ProjectPage';
import { ReviewPage } from '@/pages/reviews/ReviewPage';
import { ReviewsPage } from '@/pages/reviews/ReviewsPage';
import { ShowcasePage } from '@/pages/showcase/ShowcasePage';
import { RequestsPage } from '@/pages/requests/RequestsPage';
import { SearchPage } from '@/pages/projects/SearchPage';
import { TeamPage } from '@/pages/team/TeamPage';
import { TeamsPage } from '@/pages/team/TeamsPage';
import { TermsPage } from '@/pages/legal/TermsPage';
import { WelcomePage } from '@/pages/profile/WelcomePage';

const router = createBrowserRouter([
  {
    errorElement: <CrashPage />,
    children: [
      { path: '/login', element: <LoginPage /> },
      { path: '/signup', element: <SignupPage /> },
      { path: '/forgot-password', element: <ForgotPasswordPage /> },
      { path: '/reset-password', element: <ResetPasswordPage /> },
      {
        element: <Layout />,
        children: [
          { path: '/', element: <HomePage /> },
          { path: '/projects', element: <SearchPage /> },
          { path: '/projects/:id', element: <ProjectPage /> },
          { path: '/showcase', element: <ShowcasePage /> },
          { path: '/people/:id', element: <PersonPage /> },
          { path: '/privacy', element: <PrivacyPage /> },
          { path: '/terms', element: <TermsPage /> },
          {
            element: <SignedIn />,
            children: [
              { path: '/welcome', element: <WelcomePage /> },
              { path: '/feed', element: <FeedPage /> },
              { path: '/projects/new', element: <NewProjectPage /> },
              { path: '/reviews', element: <ReviewsPage /> },
              { path: '/reviews/:id', element: <ReviewPage /> },
              { path: '/requests', element: <RequestsPage /> },
              { path: '/teams', element: <TeamsPage /> },
              { path: '/team/:id', element: <TeamPage /> },
              { path: '/notifications', element: <NotificationsPage /> },
              { path: '/profile', element: <ProfilePage /> },
            ],
          },
          { path: '*', element: <NotFoundPage /> },
        ],
      },
    ],
  },
]);

export function App() {
  return (
    <AppData>
      <RouterProvider router={router} />
    </AppData>
  );
}
