import { PageTitle } from '@/components/PageTitle';

export function TermsPage() {
  return (
    <main className="wrap page narrow stack loose">
      <PageTitle>Terms</PageTitle>
      <h1>Terms</h1>
      <section className="stack">
        <h2>Be real</h2>
        <p>
          One account per person. Link only to work that’s yours, and confirm only what a teammate
          really did.
        </p>
      </section>
      <section className="stack">
        <h2>Be decent</h2>
        <p>
          No harassment, spam or asking teammates for money. Anyone can report or block someone, and
          accounts that break these rules can be removed.
        </p>
      </section>
      <section className="stack">
        <h2>Your work stays yours</h2>
        <p>
          Karma Sphere doesn’t own anything you build. Team repositories are public, so anyone can
          read the code. Agree with your team early on who owns the code and who can use it.
        </p>
      </section>
      <section className="stack">
        <h2>We introduce, you decide</h2>
        <p>
          We show how well people match, but we don’t check who they are. Be careful with personal
          details, and don’t pay anyone to join a project.
        </p>
      </section>
      <section className="stack">
        <h2>Price</h2>
        <p>
          Everything is free right now. If that changes, you’ll be told before you’re asked to pay
          for anything.
        </p>
      </section>
    </main>
  );
}
