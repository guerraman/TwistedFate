import type { PenaltyData, CardData } from '../types';

const PENALTY_ICONS: Record<string, string> = {
  flush:         '♦',
  straight_high: '↑',
  straight_low:  '↓',
  royal:         '♛',
};

interface Props {
  penalties: PenaltyData[];
  hand:      CardData[];
}

export function PenaltyWarning({ penalties, hand }: Props) {
  if (penalties.length === 0) return null;

  return (
    <section className="bg-amber-950/30 border border-amber-800/50 rounded-2xl p-4 space-y-2">
      <p className="text-xs text-amber-400 uppercase tracking-widest font-bold">
        ⚠ Penalty cards detectadas
      </p>
      {penalties.map((p, i) => (
        <div key={i} className="flex items-start gap-3 text-sm">
          <span className="text-amber-500 mt-0.5">{PENALTY_ICONS[p.penalty_type] ?? '!'}</span>
          <div>
            <span className="font-mono text-amber-300">
              {hand[p.card_index]?.label ?? `Carta ${p.card_index}`}
            </span>
            <span className="text-amber-600/80 ml-2">— {p.description}</span>
          </div>
        </div>
      ))}
    </section>
  );
}
