export const RANK_MEANS: Record<string, string> = {
  Working: 'Everything it promised works.',
  Solid: 'It works, and the code is clean and tested.',
  Outstanding: 'Good enough that strangers would use it.',
};

export function Rank({ rank }: { rank: string }) {
  return (
    <span className={`tag ${rank === 'Working' ? 'violet' : 'good'}`} title={RANK_MEANS[rank]}>
      {rank}
    </span>
  );
}

/** Where a finished project can be tried and read. */
export function ProjectLinks({ liveUrl, repoUrl }: { liveUrl: string; repoUrl: string }) {
  return (
    <div className="row" style={{ gap: 20 }}>
      {liveUrl && (
        <a href={liveUrl} target="_blank" rel="noopener noreferrer nofollow">
          Open the project
        </a>
      )}
      {repoUrl && (
        <a href={repoUrl} target="_blank" rel="noopener noreferrer nofollow">
          See the code
        </a>
      )}
    </div>
  );
}
