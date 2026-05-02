import { useState, useCallback } from 'react';
import type { CardData, AnalysisResult, AppPhase } from './types';
import { analyzeHand } from './services/api';
import { CardPicker } from './components/CardPicker';
import { AdvicePanel } from './components/AdvicePanel';
import { EVRanking } from './components/EVRanking';
import { PenaltyWarning } from './components/PenaltyWarning';
import { PayTable } from './components/PayTable';

export default function App() {
  const [hand,       setHand]      = useState<(CardData | null)[]>(Array(5).fill(null));
  const [result,     setResult]    = useState<AnalysisResult | null>(null);
  const [phase,      setPhase]     = useState<AppPhase>('selecting');
  const [error,      setError]     = useState<string | null>(null);
  const [showPay,    setShowPay]   = useState(false);



  const usedCards  = hand.filter(Boolean) as CardData[];

  const handleCardChange = useCallback(async (idx: number, card: CardData | null) => {
    const newHand = hand.map((c, i) => i === idx ? card : c);
    setHand(newHand);
    setResult(null);
    setError(null);

    if (newHand.every(Boolean)) {
      setPhase('analyzing');
      try {
        const res = await analyzeHand(newHand as CardData[]);
        setResult(res);
        setPhase('showing_advice');
      } catch (e: any) {
        setError(e.message);
        setPhase('selecting');
      }
    } else {
      setPhase('selecting');
    }
  }, [hand]);

  function reset() {
    setHand(Array(5).fill(null));
    setResult(null);
    setPhase('selecting');
    setError(null);
  }

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 font-mono">
      <header className="border-b border-zinc-800 px-6 py-4 flex items-center justify-between max-w-3xl mx-auto">
        <div>
          <h1 className="text-base font-bold tracking-tight">♠ JoB Advisor</h1>
          <p className="text-xs text-zinc-500">Estrategia óptima · Full Pay 9/6 · RTP 99.54%</p>
        </div>
        <div className="flex gap-3">
          <button onClick={() => setShowPay(!showPay)}
            className="text-xs text-zinc-500 hover:text-zinc-200 border border-zinc-700 rounded px-3 py-1 transition-colors">
            Pagos
          </button>
          {result && (
            <button onClick={reset}
              className="text-xs text-zinc-500 hover:text-zinc-200 border border-zinc-700 rounded px-3 py-1 transition-colors">
              Nueva mano ↺
            </button>
          )}
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-4 py-8 space-y-6">

        {/* Selección de cartas */}
        <section>
          <p className="text-xs text-zinc-500 uppercase tracking-widest mb-4">Tu mano</p>
          <div className="grid grid-cols-5 gap-2">
            {hand.map((card, i) => (
              <CardPicker
                key={i}
                value={card}
                onChange={c => handleCardChange(i, c)}
                usedCards={usedCards.filter((_, j) => {
                  const usedIdx = hand.findIndex((h, k) => h === usedCards[j] && k !== i);
                  return usedIdx !== -1 && usedIdx !== i;
                })}
                isOptimalHold={result?.optimal_held.includes(i) ?? false}
                disabled={phase === 'analyzing'}
              />
            ))}
          </div>
        </section>

        {/* Loader */}
        {phase === 'analyzing' && (
          <div className="text-center text-zinc-500 py-8">
            <p className="text-sm animate-pulse">Calculando estrategia óptima...</p>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="bg-red-950 border border-red-800 rounded-lg px-4 py-3 text-sm text-red-400">
            Error: {error}
          </div>
        )}

        {/* Resultados */}
        {result && phase === 'showing_advice' && (
          <>
            {result.penalties.length > 0 && (
              <PenaltyWarning penalties={result.penalties} hand={hand as CardData[]} />
            )}
            <AdvicePanel result={result} />
            <EVRanking options={result.all_options} />
          </>
        )}

        {/* Placeholder */}
        {phase === 'selecting' && !error && (
          <div className="text-center text-zinc-700 py-16">
            <p className="text-4xl mb-3">♠ ♥ ♦ ♣</p>
            <p className="text-sm">Selecciona las 5 cartas para ver la estrategia óptima</p>
          </div>
        )}

        {showPay && <PayTable />}
      </main>
    </div>
  );
}
