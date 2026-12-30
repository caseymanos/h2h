import { archiveMode } from '@/lib/archive';

const samples = [
  ['Cole Hocker', 'Cooper Teare', '#a=106&b=138'],
  ['Faith Kipyegon', 'Jessica Hull', '#a=18150&b=18164'],
  ['Karsten Warholm', 'Rai Benjamin', '#a=3744&b=3745'],
];

export function EmptyState() {
  return (
    <section className="py-6 max-w-xl mx-auto">
      <h2 className="text-lg font-semibold mb-2">Compare athletes</h2>
      <p className="text-sm text-text-secondary mb-6">
        Search for one athlete to see their results. Add a second to compare shared finals.
      </p>
      {archiveMode && (
        <div className="divide-y divide-border border-y border-border">
          {samples.map(([a, b, url]) => (
            <a key={url} className="flex items-center gap-2 py-4 text-sm sm:text-base hover:underline underline-offset-4" href={url}>
              <span>{a}</span><span className="text-text-secondary">vs</span><span>{b}</span>
              <span aria-hidden="true" className="ml-auto text-text-secondary">→</span>
            </a>
          ))}
        </div>
      )}
    </section>
  );
}
