import { PageTitle } from '@/components/PageTitle';

/** Plain words about what the code really does. Update it when that changes. */
export function PrivacyPage() {
  return (
    <main className="wrap page narrow stack loose">
      <PageTitle>Privacy</PageTitle>
      <h1>Privacy</h1>
      <section className="stack">
        <h2>What anyone can see</h2>
        <p>
          Your name, city, level, what you do, about text, skills and their proof links, interests,
          languages, GitHub name, finished projects, and how many you left midway. Projects you
          start are public too.
        </p>
      </section>
      <section className="stack">
        <h2>What only you can see</h2>
        <p>
          Your email, mobile number and password. The password is stored in a form nobody can read
          back. We use your email to help you log in, and will use your mobile number to confirm
          it’s really you.
        </p>
      </section>
      <section className="stack">
        <h2>What your team can see</h2>
        <p>Tasks, messages, links and weekly updates stay inside the team space.</p>
      </section>
      <section className="stack">
        <h2>GitHub</h2>
        <p>
          If you connect GitHub, we read your name, confirmed email and the list of your public
          repositories, once. We don’t keep access to your account.
        </p>
      </section>
      <section className="stack">
        <h2>Cookies and sharing</h2>
        <p>
          One cookie keeps you logged in, and another lasts a few minutes while you connect GitHub.
          There are no adverts or trackers, and we don’t sell your details.
        </p>
      </section>
    </main>
  );
}
