import type { TrackRecord } from '@/api/types';

export const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

export function count(n: number, one: string, many = `${one}s`): string {
  return `${n} ${n === 1 ? one : many}`;
}

/** "Mon, Wed and Fri" */
export function list(words: string[], last = 'and'): string {
  if (words.length < 2) return words.join('');
  return `${words.slice(0, -1).join(', ')} ${last} ${words.at(-1)}`;
}

export function dayNames(days: number[]): string {
  if (days.length === 7) return 'every day';
  return list(days.map((day) => DAYS[day] ?? ''));
}

export function initials(name: string): string {
  const words = name.trim().split(/\s+/);
  const letters = [words[0], words.length > 1 ? words.at(-1) : ''];
  return letters
    .map((word) => [...(word ?? '')][0] ?? '')
    .join('')
    .toUpperCase();
}

export function shortDate(iso: string): string {
  return new Date(iso).toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });
}

export function ago(iso: string, now = Date.now()): string {
  const minutes = Math.floor((now - new Date(iso).getTime()) / 60_000);
  if (minutes < 1) return 'just now';
  if (minutes < 60) return `${count(minutes, 'minute')} ago`;
  if (minutes < 24 * 60) return `${count(Math.floor(minutes / 60), 'hour')} ago`;
  if (minutes < 7 * 24 * 60) return `${count(Math.floor(minutes / 60 / 24), 'day')} ago`;
  return shortDate(iso);
}

export function daysLeft(iso: string, now = Date.now()): number {
  return Math.max(0, Math.ceil((new Date(iso).getTime() - now) / 86_400_000));
}

export function recordText({ finished, left_midway: left }: TrackRecord): string {
  if (!finished && !left) return 'New here, no projects yet';
  const parts = [`finished ${count(finished, 'project')}`];
  if (left) parts.push(`left ${count(left, 'project')} midway`);
  const text = parts.join(', ');
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** Remembers where somebody was going while they are away at GitHub. */
export const NEXT_KEY = 'next';

/** Only paths inside this site, so a link can't send people elsewhere after login. */
export function safeNext(next: string | null): string {
  return next && /^\/(?![/\\])/.test(next) ? next : '/feed';
}
