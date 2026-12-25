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
        <p>
          Messages, links and weekly updates stay inside the team space. When a team hands in its
          project, the mentor who reviews it also sees the tasks and who finished them.
        </p>
      </section>
      <section className="stack">
        <h2>GitHub</h2>
        <p>
          Once a day we read the public commits in your team’s repository: who made them, when, and
          their first line. Your team and its mentor see how many there were. We also check that the
          pipeline, the SonarQube scan and the live site work.
        </p>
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
