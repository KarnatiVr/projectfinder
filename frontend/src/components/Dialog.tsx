import { useEffect, useRef, type ReactNode } from 'react';
import styles from './Dialog.module.css';

/** Mount it to open it. Escape and clicks outside close it. */
export function Dialog({
  title,
  onClose,
  children,
}: {
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    dialog.current?.showModal();
  }, []);
  return (
    <dialog
      ref={dialog}
      className={styles.dialog}
      aria-label={title}
      onClose={onClose}
      onClick={(event) => event.target === event.currentTarget && onClose()}
    >
      <div className={`stack ${styles.inside}`}>
        <h2>{title}</h2>
        {children}
      </div>
    </dialog>
  );
}
