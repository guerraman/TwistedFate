import { useState } from 'react';
import type { HoldOption } from '../types';

interface Props { options: HoldOption[] }

export function EVRanking({ options }: Props) {
  const [expanded, setExpanded] = useState(false);
  const shown = expanded ? options : options.slice(0, 8);
  const maxEv  = options[0]?.ev ?? 1;

  return (
    <section className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
      <p className="text-xs text-zinc-500 uppercase tracking-widest mb-3">
        Ranking de las {options.length} opciones · ordenadas por EV
      </p>

      <div className="space-y-1">
        {shown.map((opt, idx) => {
          const labels = opt.held_labels.length > 0
            ? opt.held_labels.join('  ')
            : 'Descartar todo';
          const barW = maxEv > 0 ? (opt.ev / maxEv) * 100 : 0;

          return (
            <div key={idx} className={`relative px-3 py-2 rounded-lg overflow-hidden
              ${opt.is_optimal ? 'bg-green-900/20 border border-green-800/40' : 'hover:bg-zinc-800/50'}`}>
              {/* Barra de progreso de fondo */}
              <div className="absolute inset-y-0 left-0 bg-zinc-800/40 transition-all"
                   style={{ width: `${barW}%` }} />
              <div className="relative flex items-center justify-between text-sm">
                <div className="flex items-center gap-3">
                  {opt.is_optimal
                    ? <span className="text-green-400 text-xs">★</span>
                    : <span className="text-zinc-600 text-xs w-3">{idx + 1}</span>
                  }
                  <span className={`font-mono text-xs ${opt.is_optimal ? 'text-white' : 'text-zinc-400'}`}>
                    {labels}
                  </span>
                </div>
                <span className={`font-bold tabular-nums text-xs ml-4
                  ${opt.is_optimal ? 'text-green-400' : 'text-zinc-500'}`}>
                  {opt.ev.toFixed(4)}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {options.length > 8 && (
        <button onClick={() => setExpanded(!expanded)}
          className="mt-3 text-xs text-zinc-600 hover:text-zinc-400 w-full text-center transition-colors py-1">
          {expanded ? '↑ Ver menos' : `↓ Ver las ${options.length - 8} opciones restantes`}
        </button>
      )}
    </section>
  );
}
