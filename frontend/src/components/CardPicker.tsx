import { useState } from 'react';
import type { CardData } from '../types';

const RANK_LABELS: Record<number, string> = {
  2:'2',3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',
  10:'10',11:'J',12:'Q',13:'K',14:'A'
};
const SUIT_SYMBOLS: Record<number, string> = { 0:'♣',1:'♦',2:'♥',3:'♠' };
const RED_SUITS = [1, 2];
const ALL_RANKS = [2,3,4,5,6,7,8,9,10,11,12,13,14];
const ALL_SUITS = [0,1,2,3];

interface Props {
  value:          CardData | null;
  onChange:       (card: CardData | null) => void;
  usedCards:      CardData[];
  isOptimalHold:  boolean;
  disabled?:      boolean;
}

export function CardPicker({ value, onChange, usedCards, isOptimalHold, disabled }: Props) {
  const [open,         setOpen]         = useState(false);
  const [selectedRank, setSelectedRank] = useState<number | null>(null);

  function isUsed(rank: number, suit: number) {
    return usedCards.some(c => c.rank === rank && c.suit === suit);
  }

  function select(rank: number, suit: number) {
    if (!isUsed(rank, suit)) {
      onChange({ rank, suit, label: `${RANK_LABELS[rank]}${SUIT_SYMBOLS[suit]}` });
      setOpen(false);
      setSelectedRank(null);
    }
  }

  const borderClass = value
    ? isOptimalHold
      ? 'border-green-500 shadow-green-900/20 shadow-lg'
      : 'border-zinc-600'
    : 'border-zinc-700 border-dashed';

  const isRed = value && RED_SUITS.includes(value.suit);

  return (
    <div className="relative">
      <button
        onClick={() => !disabled && setOpen(!open)}
        disabled={disabled}
        className={`w-full aspect-[2/3] rounded-xl border-2 ${borderClass}
          flex flex-col items-center justify-center bg-zinc-900
          hover:bg-zinc-800 transition-all select-none
          ${disabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}`}
      >
        {value ? (
          <>
            <span className={`text-xl font-black leading-none ${isRed ? 'text-red-400' : 'text-white'}`}>
              {RANK_LABELS[value.rank]}
            </span>
            <span className={`text-lg leading-none ${isRed ? 'text-red-400' : 'text-zinc-400'}`}>
              {SUIT_SYMBOLS[value.suit]}
            </span>
            {isOptimalHold && (
              <span className="absolute bottom-1.5 text-[8px] font-black text-green-400 tracking-[0.2em]">
                HOLD
              </span>
            )}
          </>
        ) : (
          <span className="text-zinc-600 text-xl font-bold">?</span>
        )}
      </button>

      {open && !disabled && (
        <div className="absolute z-50 top-full mt-1 left-1/2 -translate-x-1/2
          bg-zinc-900 border border-zinc-700 rounded-xl shadow-2xl shadow-black/50 p-3 w-56">

          {!selectedRank ? (
            <>
              <p className="text-xs text-zinc-500 mb-2">Valor</p>
              <div className="grid grid-cols-4 gap-1">
                {ALL_RANKS.map(r => (
                  <button key={r} onClick={() => setSelectedRank(r)}
                    className="text-xs py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 font-bold transition-colors">
                    {RANK_LABELS[r]}
                  </button>
                ))}
              </div>
            </>
          ) : (
            <>
              <button onClick={() => setSelectedRank(null)}
                className="text-xs text-zinc-500 hover:text-zinc-300 mb-2 flex items-center gap-1 transition-colors">
                ← {RANK_LABELS[selectedRank]}
              </button>
              <p className="text-xs text-zinc-500 mb-2">Palo</p>
              <div className="grid grid-cols-2 gap-2">
                {ALL_SUITS.map(s => {
                  const used = isUsed(selectedRank, s);
                  const red  = RED_SUITS.includes(s);
                  return (
                    <button key={s} onClick={() => !used && select(selectedRank, s)}
                      disabled={used}
                      className={`py-3 rounded-lg text-xl font-bold transition-colors
                        ${used
                          ? 'opacity-20 cursor-not-allowed bg-zinc-800'
                          : `bg-zinc-800 hover:bg-zinc-700 ${red ? 'text-red-400' : 'text-white'}`
                        }`}>
                      {SUIT_SYMBOLS[s]}
                    </button>
                  );
                })}
              </div>
            </>
          )}

          {value && (
            <button onClick={() => { onChange(null); setOpen(false); setSelectedRank(null); }}
              className="mt-3 w-full text-xs text-zinc-600 hover:text-red-400 py-1.5 transition-colors border-t border-zinc-800">
              Quitar carta
            </button>
          )}
        </div>
      )}
    </div>
  );
}
