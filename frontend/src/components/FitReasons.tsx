import type { Fit, Reason } from '@/api/types';
import { MatchLines } from './MatchLines';

const FOR_OWNERS_PARTLY: Partial<Record<Reason['key'], string>> = {
  skill: 'Has some of the skills, with proof',
  days: 'Free on some of the same days',
};

/** What each reason means to somebody deciding about an applicant. */
const FOR_OWNERS: Record<Reason['key'], [met: string, unmet: string]> = {
  skill: ['Has the skills for this role, with proof', 'Missing or unproven skills for this role'],
  hours: ['Has the hours', 'Has fewer hours than you asked for'],
  days: ['Free on the same days', 'Few or no days in common'],
  level: ['At the right level', 'Below the level you asked for'],
  interest: ['Interested in this topic', 'Topic isn’t in their interests'],
  language: ['Speaks one of your languages', 'No language in common'],
};

function forOwners({ key, points, out_of: outOf, is_met: isMet }: Reason): string {
  const partly = isMet && points < outOf ? FOR_OWNERS_PARTLY[key] : undefined;
  return partly ?? FOR_OWNERS[key][isMet ? 0 : 1];
}

export function FitScore({ fit }: { fit: Fit }) {
  return <span className={`tag ${fit.is_strong ? 'good' : ''}`}>{fit.score}% match</span>;
}

/** The score, point by point, so nobody has to trust a bare number. */
export function FitReasons({ fit, forOwner = false }: { fit: Fit; forOwner?: boolean }) {
  return (
    <MatchLines
      lines={fit.reasons.map((reason) => ({
        key: reason.key,
        isMet: reason.is_met,
        isOptional: reason.key === 'interest',
        text: forOwner ? forOwners(reason) : reason.text,
        note: (
          <>
            {reason.points}/{reason.out_of}
            <span className="visually-hidden"> points</span>
          </>
        ),
      }))}
    />
  );
}
