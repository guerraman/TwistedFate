import type { CardData, AnalysisResult } from '../types';

const BASE = 'http://localhost:8000';

export async function analyzeHand(hand: CardData[]): Promise<AnalysisResult> {
  const res = await fetch(`${BASE}/api/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      hand: hand.map(c => ({ rank: c.rank, suit: c.suit }))
    }),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail ?? 'Error del servidor');
  }
  return res.json();
}

export async function saveHand(payload: {
  session_id: string;
  hand: CardData[];
  player_held: number[];
  optimal_held: number[];
  player_ev: number;
  optimal_ev: number;
  current_hand: string;
  optimal_target: string;
}) {
  await fetch(`${BASE}/api/history/save`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export async function getHistory(sessionId: string) {
  const res = await fetch(`${BASE}/api/history/${sessionId}`);
  return res.json();
}
