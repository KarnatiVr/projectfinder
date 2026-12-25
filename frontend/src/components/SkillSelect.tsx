import { useCatalog } from '@/auth/AuthContext';
import { Select } from './Fields';

interface Props {
  label: string;
  hint?: string;
  chosen: string[];
  max: number;
  onAdd: (skill: string) => void;
}

/** Adds one skill at a time from the list. */
export function SkillSelect({ label, hint, chosen, max, onAdd }: Props) {
  const { skills } = useCatalog();
  const isFull = chosen.length >= max;
  return (
    <Select
      label={label}
      hint={hint}
      empty={isFull ? `That’s all ${max}` : 'Add a skill'}
      disabled={isFull}
      options={skills.filter((skill) => !chosen.includes(skill))}
      value=""
      onChange={(event) => event.target.value && onAdd(event.target.value)}
    />
  );
}
