/** What the team reads while it does the setup. Keys match backend/app/domain/setup.py. */
export interface Guide {
  why: string;
  how: string[];
  stuck?: string;
  linkLabel?: string;
  linkExample?: string;
  docs?: [name: string, url: string];
}

export const GUIDES: Record<string, Guide> = {
  repo: {
    why: 'A repository is where your team’s code lives. Everyone works on the same copy, and every change is kept with its author.',
    how: [
      'One person creates a new repository on GitHub. Choose Public, and tick “Add a README file”.',
      'Open Settings, then Collaborators, and invite every teammate.',
      'Everyone accepts the invitation from their email.',
      'In the README, write one paragraph about what you’re building and for whom.',
    ],
    stuck: 'It has to be public, or the free tools in the next steps can’t read it.',
    linkLabel: 'Repository address',
    linkExample: 'github.com/you/project',
    docs: ['GitHub: create a repository', 'https://docs.github.com/en/repositories'],
  },
  local: {
    why: 'If the project only runs on one computer, one person ends up doing all the work.',
    how: [
      'Agree on the folder structure and start the smallest version that shows something on screen.',
      'Everyone downloads the repository with git clone and starts it on their own computer.',
      'Write the exact steps in the README, including the versions you use.',
      'List the settings the project needs in a file called .env.example, without real values.',
      'Add .env to .gitignore, so passwords never reach GitHub.',
    ],
    stuck:
      'Tick this only when every teammate has it running. The best test is someone following the README without help.',
  },
  protect: {
    why: 'Nobody should be able to break the project for everyone else by accident. Companies work this way too.',
    how: [
      'In the repository, open Settings, then Rules, and add a rule for the main branch.',
      'Require a pull request with one approval before anything is merged.',
      'Try it: make a branch, change one line, open a pull request, and let a teammate approve it.',
    ],
    stuck: 'From now on, every task goes branch, pull request, approval, merge.',
    docs: [
      'GitHub: protect a branch',
      'https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository',
    ],
  },
  pipeline: {
    why: 'A pipeline builds and tests your code on every change, so mistakes show up in minutes and not on the live site.',
    how: [
      'Create a file in .github/workflows, for example checks.yml. GitHub Actions runs it for you.',
      'Make it run on every pull request and on every push to main.',
      'Add steps that install your project, check the code style, run the tests and build it.',
      'Write at least one real test, so there’s something to run.',
      'Merge it, open the Actions tab, and wait for the green tick.',
    ],
    stuck:
      'Red cross? Open the failed step and read the last lines. The reason is nearly always there.',
    docs: ['GitHub Actions: first steps', 'https://docs.github.com/en/actions'],
  },
  scan: {
    why: 'SonarQube reads your code like a strict teammate. It finds bugs, security problems and copied code.',
    how: [
      'Sign in to sonarcloud.io with GitHub and import your repository. It’s free for public ones.',
      'Create a token there, and save it in GitHub under Settings, Secrets and variables, Actions, as SONAR_TOKEN.',
      'Add the SonarQube scan as a step in your pipeline.',
      'Push a change, then open your project on sonarcloud.io and fix the most serious problem it found.',
    ],
    stuck:
      'If the scan complains about two analyses, switch off Automatic Analysis in SonarQube’s settings.',
    linkLabel: 'Your project’s address on SonarQube',
    linkExample: 'sonarcloud.io/project/overview?id=…',
    docs: ['SonarQube Cloud: getting started', 'https://docs.sonarsource.com/sonarqube-cloud/'],
  },
  database: {
    why: 'A database keeps your data when the app restarts. Neon gives you Postgres for free, with no card.',
    how: [
      'One person creates a project on neon.com and copies the connection string.',
      'Put it in your .env file, and share it with teammates privately, never on GitHub or here.',
      'Create your tables with migration files, so everyone gets the same ones.',
      'Make a second branch of the database for testing, so nobody deletes real data.',
    ],
    stuck:
      'If the connection string ever lands on GitHub, reset the password on Neon straight away.',
    docs: ['Neon: getting started', 'https://neon.com/docs'],
  },
  live: {
    why: 'A project other people can open is worth far more than one that runs on your computer.',
    how: [
      'Only a frontend? Use Cloudflare Pages. With a backend, use a Render web service.',
      'Connect your GitHub repository, so every merge to main goes online by itself.',
      'Add your settings, such as the database address, on the hosting page. Never in the code.',
      'Open the address on your phone and try it like a stranger would.',
    ],
    stuck:
      'A free Render site sleeps when nobody uses it. Our check waits while it wakes up, which takes about a minute.',
    linkLabel: 'Address of your site',
    linkExample: 'your-project.onrender.com or your-project.pages.dev',
    docs: ['Render: web services', 'https://render.com/docs/web-services'],
  },
};
