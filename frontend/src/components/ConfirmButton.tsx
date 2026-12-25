import { useState, type ReactNode } from 'react';
import { useSubmit } from '@/hooks/useSubmit';
import { Dialog } from './Dialog';
import { FormError } from './Status';

interface Props {
  label: string; // the same words on the button that opens it and the one that does it
  title: string;
  children: ReactNode; // what will happen
  action: () => Promise<unknown>;
  className?: string;
}

/** For anything that can't be undone: says what will happen, then asks. */
export function ConfirmButton({
  label,
  title,
  children,
  action,
  className = 'text-button danger',
}: Props) {
  const [isOpen, setIsOpen] = useState(false);
  const { run, isBusy, error } = useSubmit();
  return (
    <>
      <button type="button" className={className} onClick={() => setIsOpen(true)}>
        {label}
      </button>
      {isOpen && (
        <Dialog title={title} onClose={() => setIsOpen(false)}>
          {children}
          <FormError>{error}</FormError>
          <div className="row">
            <button
              className="button"
              disabled={isBusy}
              onClick={() => void run(action).then((worked) => worked && setIsOpen(false))}
            >
              {label}
            </button>
            <button className="button quiet" onClick={() => setIsOpen(false)}>
              Cancel
            </button>
          </div>
        </Dialog>
      )}
    </>
  );
}
