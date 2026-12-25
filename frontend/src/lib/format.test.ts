import { describe, expect, it } from 'vitest';
import { ago, count, dayNames, daysLeft, initials, list, recordText, safeNext } from './format';

describe('format', () => {
  it('counts', () => {
    expect(count(1, 'week')).toBe('1 week');
    expect(count(0, 'week')).toBe('0 weeks');
  });

  it('joins words', () => {
    expect(list([])).toBe('');
    expect(list(['React'])).toBe('React');
    expect(list(['React', 'Go', 'SQL'])).toBe('React, Go and SQL');
    expect(dayNames([0, 2])).toBe('Mon and Wed');
    expect(dayNames([0, 1, 2, 3, 4, 5, 6])).toBe('every day');
  });

  it('shortens names', () => {
    expect(initials('Meera')).toBe('M');
    expect(initials(' Karnati Venkat  Raja ')).toBe('KR');
    expect(initials('')).toBe('');
  });

  it('says how long ago something was', () => {
    const now = Date.parse('2027-01-10T12:00:00Z');
    expect(ago('2027-01-10T12:00:00Z', now)).toBe('just now');
    expect(ago('2027-01-10T11:59:00Z', now)).toBe('1 minute ago');
    expect(ago('2027-01-10T09:00:00Z', now)).toBe('3 hours ago');
    expect(ago('2027-01-08T12:00:00Z', now)).toBe('2 days ago');
    expect(daysLeft('2027-01-12T13:00:00Z', now)).toBe(3);
    expect(daysLeft('2027-01-09T12:00:00Z', now)).toBe(0);
  });

  it('describes a record without hiding anything', () => {
    expect(recordText({ finished: 0, left_midway: 0 })).toBe('New here, no projects yet');
    expect(recordText({ finished: 2, left_midway: 1 })).toBe(
      'Finished 2 projects, left 1 project midway',
    );
  });

  it('never leaves the site after login', () => {
    expect(safeNext('/projects/1')).toBe('/projects/1');
    for (const bad of [null, '', 'https://evil.com', '//evil.com', '/\\evil.com']) {
      expect(safeNext(bad)).toBe('/feed');
    }
  });
});
