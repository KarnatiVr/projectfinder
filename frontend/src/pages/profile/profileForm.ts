import type { Me, ProfileUpdate } from '@/api/types';

export function profileOf(me: Me): ProfileUpdate {
  const { name, mobile, status, city, about, days, languages, interests, skills } = me;
  return {
    name,
    mobile,
    status,
    city,
    about,
    days,
    languages,
    interests,
    skills,
    hours_per_week: me.hours_per_week || 6,
  };
}

/** The first thing missing in each part of the form, or an empty string. */
export const PROBLEMS = {
  skills: (form: ProfileUpdate) =>
    form.skills.length ? '' : 'Add at least one skill, even one you’re still learning.',
  about: (form: ProfileUpdate) => {
    if (!form.name.trim()) return 'Enter your name.';
    if (!/^[6-9]\d{9}$/.test(form.mobile)) return 'Enter a 10-digit Indian mobile number.';
    return form.status ? '' : 'Choose what you do right now.';
  },
  time: (form: ProfileUpdate) => {
    if (!form.days.length) return 'Pick at least one day.';
    if (!form.languages.length) return 'Pick at least one language.';
    return form.interests.length ? '' : 'Pick at least one interest.';
  },
};
