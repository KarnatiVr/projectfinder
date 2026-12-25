// Mirrors backend/app/schemas. Change both together.

export interface Catalog {
  levels: string[];
  ranks: string[];
  statuses: string[];
  roles: string[];
  topics: string[];
  languages: string[];
  skills: string[];
  has_github: boolean;
  has_email: boolean;
}

export interface Person {
  id: string;
  name: string;
}

export interface Skill {
  name: string;
  proof_url: string;
}

export interface TrackRecord {
  finished: number;
  left_midway: number;
}

export interface Me {
  id: string;
  name: string;
  email: string;
  mobile: string;
  status: string;
  city: string;
  about: string;
  level: string;
  hours_per_week: number;
  days: number[];
  languages: string[];
  interests: string[];
  skills: Skill[];
  github_login: string;
  is_onboarded: boolean;
  is_accountable: boolean;
  is_mentor: boolean;
  is_admin: boolean;
  start_problem: string;
  can_join: boolean;
  join_problem: string;
  record: TrackRecord;
  unread: number;
  requests_waiting: number;
  reviews_waiting: number;
}

export interface Experience {
  has_finished_alone: boolean;
  has_worked_in_team: boolean;
  has_put_live: boolean;
  has_been_paid: boolean;
}

export interface ProfileUpdate {
  name: string;
  mobile: string;
  status: string;
  city: string;
  about: string;
  hours_per_week: number;
  days: number[];
  languages: string[];
  interests: string[];
  skills: Skill[];
  experience?: Experience;
}

export interface FinishedWork {
  project_id: string;
  title: string;
  topic: string;
  role: string;
  credit: string;
  finished_at: string;
  rank: string;
  repo_url: string;
  live_url: string;
  confirmed_by: Person[];
}

export interface PublicProfile {
  id: string;
  name: string;
  status: string;
  city: string;
  about: string;
  level: string;
  interests: string[];
  languages: string[];
  skills: Skill[];
  github_login: string;
  is_mentor: boolean;
  mentored: number;
  record: TrackRecord;
  work: FinishedWork[];
  joined_at: string;
}

export interface Notification {
  id: string;
  text: string;
  path: string;
  created_at: string;
  read_at: string | null;
}

export interface Reason {
  key: 'skill' | 'hours' | 'days' | 'level' | 'interest' | 'language';
  text: string;
  points: number;
  out_of: number;
  is_met: boolean;
}

export interface Fit {
  score: number;
  is_strong: boolean;
  reasons: Reason[];
}

export interface Role {
  id: string;
  name: string;
  skills: string[];
  member: Person | null;
}

export interface Project {
  id: string;
  title: string;
  summary: string;
  topic: string;
  level: string;
  weeks: number;
  hours_per_week: number;
  days: number[];
  languages: string[];
  status: 'open' | 'review' | 'finished' | 'closed';
  created_at: string;
  owner: Person;
  open_roles: Role[];
  team: Person[];
  fit: Fit | null;
  is_saved: boolean;
}

export interface Requirement {
  id: string;
  text: string;
  is_met: boolean;
}

export interface ProjectDetail extends Project {
  requirements: Requirement[];
  rank: string;
  repo_url: string;
  live_url: string;
  roles: Role[];
  owner_record: TrackRecord;
  my_place: 'visitor' | 'none' | 'pending' | 'member' | 'owner';
  my_request_id: string | null;
}

export interface RoleInput {
  name: string;
  skills: string[];
}

export interface ProjectCreate {
  title: string;
  summary: string;
  topic: string;
  level: string;
  weeks: number;
  hours_per_week: number;
  days: number[];
  languages: string[];
  requirements: string[];
  roles: RoleInput[];
}

export interface Feed {
  top: Project | null;
  strong: Project[];
  interests: Project[];
  one_change: Project[];
  hidden: number;
}

export interface ReceivedRequest {
  id: string;
  project_id: string;
  project_title: string;
  role: string;
  note: string;
  created_at: string;
  applicant: Person & {
    status: string;
    city: string;
    level: string;
    github_login: string;
    skills: Skill[];
    record: TrackRecord;
  };
  fit: Fit;
}

export interface SentRequest {
  id: string;
  project_id: string;
  project_title: string;
  role: string;
  status: 'pending' | 'accepted' | 'declined' | 'withdrawn';
  created_at: string;
}

export interface Requests {
  received: ReceivedRequest[];
  sent: SentRequest[];
}

export interface TeamCard {
  id: string;
  title: string;
  status: 'open' | 'review' | 'finished';
  role: string;
  team: Person[];
  needs_check_in: boolean;
}

export interface CheckIn {
  week: number;
  done: string;
  next_up: string;
  blocker: string;
  created_at: string;
}

export interface Member {
  id: string;
  person: Person;
  role: string;
  is_owner: boolean;
  is_me: boolean;
  joined_at: string;
  trial_ends_at: string | null;
  is_quiet: boolean;
  needs_check_in: boolean;
  last_check_in: CheckIn | null;
  credit: string;
  confirmed_by: Person[];
}

export type Stage = 'todo' | 'doing' | 'done';

export interface Task {
  id: string;
  title: string;
  details: string;
  week: number;
  stage: Stage;
  assignee_id: string | null;
  commit_sha: string;
  commit_url: string;
  commit_author: string;
  sent_back: string;
}

export interface SetupStep {
  key: string;
  name: string;
  needs_link: boolean;
  can_skip: boolean;
  is_done: boolean;
  is_skipped: boolean;
  url: string;
  done_by: Person | null;
}

export interface Activity {
  days: { day: string; commits: number }[];
  by_person: Record<string, number>;
  last_commit_at: string | null;
  checked_at: string | null;
  is_quiet: boolean;
}

export interface Review {
  id: string;
  reviewer: Person | null;
  submitted_at: string;
  decided_at: string | null;
  is_approved: boolean;
  feedback: string;
}

export interface Message {
  id: string;
  person: Person;
  text: string;
  created_at: string;
}

export interface Workspace {
  project: Project;
  is_owner: boolean;
  week: number;
  shared_days: number[];
  can_leave_freely: boolean;
  requirements: Requirement[];
  setup: SetupStep[];
  activity: Activity;
  submit_problem: string;
  review: Review | null;
  members: Member[];
  tasks: Task[];
  messages: Message[];
  links: { id: string; label: string; url: string }[];
}

export interface CheckQuestion {
  id: string;
  text: string;
  options: string[];
}

export interface ReviewCard {
  project_id: string;
  title: string;
  topic: string;
  mentor: Person;
  reviewer: Person | null;
  submitted_at: string;
}

export interface ReviewQueue {
  mine: ReviewCard[];
  free: ReviewCard[];
}

export interface ReviewDetail {
  project_id: string;
  title: string;
  summary: string;
  topic: string;
  level: string;
  weeks: number;
  mentor: Person;
  is_mine: boolean;
  submitted_at: string;
  requirements: Requirement[];
  setup: SetupStep[];
  tasks: Task[];
  team: { person: Person; role: string; tasks: number; commits: number }[];
  evidence: {
    lines: number;
    is_tiny: boolean;
    gate: string;
    bugs: number;
    vulnerabilities: number;
    smells: number;
    coverage: number | null;
  };
  earlier_feedback: string;
}

export interface ShowcaseCard {
  id: string;
  title: string;
  summary: string;
  topic: string;
  rank: string;
  repo_url: string;
  live_url: string;
  finished_at: string;
  team: Person[];
  mentor: Person;
}
