import { useState } from 'react';

export function CopyLink({ label }: { label: string }) {
  const [isCopied, setIsCopied] = useState(false);
  async function copy() {
    await navigator.clipboard.writeText(window.location.href.split(/[?#]/)[0] ?? '');
    setIsCopied(true);
  }
  return (
    <button className="text-button" onClick={() => void copy()}>
      <span aria-live="polite">{isCopied ? 'Link copied' : label}</span>
    </button>
  );
}
