export interface CardData {
  rank: number;  // 2-14
  suit: number;  // 0-3
  label: string; // "J♠", "Q♥", etc.
}

export interface HoldOption {
  held_indices: number[];
  held_labels:  string[];
  ev:           number;
  is_optimal:   boolean;
}

export interface PenaltyData {
  card_index:   number;
  penalty_type: string;  // "flush" | "straight_high" | "straight_low" | "royal"
  severity:     number;
  description:  string;
}

export interface AnalysisResult {
  optimal_held:   number[];
  optimal_labels: string[];
  discard_labels: string[];
  optimal_ev:     number;
  current_hand:   string;
  is_winning_now: boolean;
  strategy_rule:  string;
  strategy_level: number;
  target_hand:    string;
  confidence:     'alta' | 'media' | 'baja';
  headline:       string;
  explanation:    string;
  penalties:      PenaltyData[];
  all_options:    HoldOption[];
}

export type AppPhase = 'selecting' | 'analyzing' | 'showing_advice';
