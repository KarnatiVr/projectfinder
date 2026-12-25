import type { ReactNode } from 'react';
import { Logo } from '@/components/Header';
import { ExampleRecord } from '@/components/ExampleRecord';
import styles from './AuthLayout.module.css';

export function AuthLayout({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className={styles.page}>
      <main className={styles.main}>
        <Logo />
        <div className={`stack ${styles.form}`}>
          <h1>{title}</h1>
          {children}
        </div>
      </main>
      <aside className={styles.side}>
        <ExampleRecord />
      </aside>
    </div>
  );
}
