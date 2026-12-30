import type { SelectedAthlete, HeadToHeadRecord } from '@/lib/types';
import { AthleteCard } from './AthleteCard';

interface Props {
  athleteA: SelectedAthlete;
  athleteB: SelectedAthlete;
  record: HeadToHeadRecord;
}

export function RecordSummary({ athleteA, athleteB, record }: Props) {
  const total = record.winsA + record.winsB + record.ties;
  const pctA = total > 0 ? (record.winsA / total) * 100 : 50;
  const pctB = total > 0 ? (record.winsB / total) * 100 : 50;
  const pctTie = total > 0 ? (record.ties / total) * 100 : 0;

  return (
    <div className="card animate-fade-in">
      <div className="flex items-center justify-between mb-6">
        <AthleteCard athlete={athleteA} wins={record.winsA} color="a" />

        <div className="text-center px-2 sm:px-4 shrink-0">
          <p className="text-sm text-text-secondary mb-1">Head-to-Head</p>
          <p className="text-2xl font-bold font-mono tabular-nums">
            {record.winsA} – {record.winsB}
          </p>
          {record.ties > 0 && (
            <p className="text-xs text-text-secondary mt-1">
              {record.ties} {record.ties === 1 ? 'tie' : 'ties'}
            </p>
          )}
          <p className="text-xs text-text-secondary mt-1">
            {record.total} {record.total === 1 ? 'race' : 'races'}
          </p>
        </div>

        <AthleteCard athlete={athleteB} wins={record.winsB} color="b" />
      </div>

      {/* Tug-of-war bar */}
      <div className="h-3 rounded-full overflow-hidden flex bg-bg-tertiary motion-safe:[&>div]:transition-[width]">
        <div
          className="bg-athlete-a rounded-l-full"
          style={{ width: `${pctA}%` }}
        />
        {pctTie > 0 && (
          <div
            className="bg-text-muted/40"
            style={{ width: `${pctTie}%` }}
          />
        )}
        <div
          className="bg-athlete-b rounded-r-full"
          style={{ width: `${pctB}%` }}
        />
      </div>
    </div>
  );
}
