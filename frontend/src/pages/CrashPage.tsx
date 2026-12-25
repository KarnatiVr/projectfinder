import { Problem } from '@/components/Status';

export function CrashPage() {
  return (
    <Problem
      message="Something broke on this page. Loading it again usually fixes it."
      retry={() => window.location.reload()}
    />
  );
}
