import type { AnalysisResult } from '../types';

const LEVEL_COLORS = [
  'text-yellow-400',   // 0 - mano completa
  'text-green-400',    // 1 - 4 a premium
  'text-green-300',    // 2 - trío/SF4
  'text-blue-400',     // 3 - pareja/flush4
  'text-blue-300',     // 4 - construcciones
  'text-zinc-400',     // 5 - cartas sueltas
  'text-red-400',      // 6 - basura
];

const CONFIDENCE_BADGE = {
  alta:  'bg-green-900/40 text-green-400 border-green-800',
  media: 'bg-yellow-900/40 text-yellow-400 border-yellow-800',
  baja:  'bg-zinc-800 text-zinc-400 border-zinc-700',
};

interface Props { result: AnalysisResult }

export function AdvicePanel({ result }: Props) {
  return (
    <section className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5 space-y-4">

      {/* Encabezado */}
      <div className="flex items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className={`text-xs font-bold uppercase tracking-widest ${LEVEL_COLORS[result.strategy_level]}`}>
              Nivel {result.strategy_level}
            </span>
            <span className={`text-xs px-2 py-0.5 rounded border ${CONFIDENCE_BADGE[result.confidence]}`}>
              Confianza {result.confidence}
            </span>
          </div>
          <h2 className="text-base font-bold text-white">{result.headline}</h2>
          <p className="text-xs text-zinc-500">Objetivo: <span className="text-zinc-300">{result.target_hand}</span></p>
        </div>
        <div className="text-right shrink-0">
          <p className="text-xs text-zinc-500">EV óptimo</p>
          <p className="text-2xl font-bold text-green-400 tabular-nums">{result.optimal_ev.toFixed(3)}</p>
        </div>
      </div>

      {/* Conservar / Descartar */}
      <div className="grid grid-cols-2 gap-4 pt-1 border-t border-zinc-800">
        <div>
          <p className="text-xs text-green-500 mb-2">✓ Conservar</p>
          <div className="flex flex-wrap gap-1.5">
            {result.optimal_labels.length > 0
              ? result.optimal_labels.map(l => (
                  <span key={l}
                    className="bg-green-900/30 border border-green-700 text-green-300 text-sm font-mono px-2 py-0.5 rounded">
                    {l}
                  </span>
                ))
              : <span className="text-zinc-600 text-sm">Ninguna — descartar todo</span>
            }
          </div>
        </div>
        <div>
          <p className="text-xs text-red-500 mb-2">✗ Descartar</p>
          <div className="flex flex-wrap gap-1.5">
            {result.discard_labels.map(l => (
              <span key={l}
                className="bg-red-900/20 border border-red-800 text-red-400 text-sm font-mono px-2 py-0.5 rounded">
                {l}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Explicación */}
      <p className="text-sm text-zinc-400 leading-relaxed">{result.explanation}</p>

      {/* Mano ganadora actual */}
      {result.is_winning_now && (
        <div className="bg-yellow-900/20 border border-yellow-800/40 rounded-lg px-3 py-2">
          <p className="text-xs text-yellow-400">
            Mano actual: <strong className="text-yellow-300">{result.current_hand}</strong>
            {' '}— ya tienes pago garantizado.
          </p>
        </div>
      )}
    </section>
  );
}
