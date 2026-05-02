"""
Combina los resultados del ev_solver, decision_tree y penalty_engine
para generar un objeto de consejo completo que el frontend puede mostrar.
"""
from typing import List
from dataclasses import dataclass, field
from .cards import Card
from .hand_evaluator import evaluate
from .ev_solver import solve
from .decision_tree import apply_decision_tree, StrategyDecision
from .penalty_engine import detect_penalties, Penalty

@dataclass
class HoldOption:
    held_indices: List[int]
    held_labels:  List[str]
    ev:           float
    is_optimal:   bool = False

@dataclass
class AdviceResponse:
    # Decisión óptima
    optimal_held:   List[int]
    optimal_labels: List[str]
    discard_labels: List[str]
    optimal_ev:     float

    # Mano actual
    current_hand:   str
    is_winning_now: bool

    # Árbol de decisión
    strategy_rule:  str
    strategy_level: int
    target_hand:    str
    confidence:     str

    # Texto de consejo
    headline:    str
    explanation: str

    # Penalizaciones detectadas
    penalties: List[Penalty] = field(default_factory=list)

    # Ranking completo de las 32 opciones
    all_options: List[HoldOption] = field(default_factory=list)

    # EV perdido si el jugador tomó otra decisión
    ev_loss_vs_suboptimal: dict = field(default_factory=dict)

def analyze(hand: List[Card]) -> AdviceResponse:
    """
    Función principal del backend.
    Analiza una mano completa y retorna el consejo óptimo completo.
    """
    # 1. Evaluar mano actual
    current_hand, current_pay = evaluate(hand)
    is_winning = current_pay > 0

    # 2. Árbol de decisión (rápido, O(n))
    decision: StrategyDecision = apply_decision_tree(hand)

    # 3. EV exacto de las 32 combinaciones (puede tardar ~0.5s para manos complejas)
    ev_results = solve(hand)  # [(held_indices_tuple, ev), ...]
    best_indices_tuple, best_ev = ev_results[0]
    best_indices = list(best_indices_tuple)

    # 4. Penalizaciones en la decisión óptima
    penalties = detect_penalties(hand, best_indices)

    # 5. Construir labels
    optimal_labels  = [hand[i].label() for i in best_indices]
    discard_indices = [i for i in range(5) if i not in best_indices]
    discard_labels  = [hand[i].label() for i in discard_indices]

    # 6. Construir ranking completo
    all_options = [
        HoldOption(
            held_indices=list(idx_tuple),
            held_labels=[hand[i].label() for i in idx_tuple],
            ev=round(ev, 4),
            is_optimal=(list(idx_tuple) == best_indices)
        )
        for idx_tuple, ev in ev_results
    ]

    # 7. Usar la explicación del árbol de decisión como headline
    headline    = decision.rule_name
    explanation = decision.explanation

    # Si el árbol y el solver discrepan (raro pero posible en penalty cards extremas),
    # usar el resultado del solver (más preciso) pero mantener la explicación del árbol
    final_held = best_indices  # solver siempre es la fuente de verdad del EV

    return AdviceResponse(
        optimal_held   = final_held,
        optimal_labels = optimal_labels,
        discard_labels = discard_labels,
        optimal_ev     = round(best_ev, 4),
        current_hand   = current_hand,
        is_winning_now = is_winning,
        strategy_rule  = decision.rule_name,
        strategy_level = decision.strategy_level,
        target_hand    = decision.target_hand,
        confidence     = decision.confidence,
        headline       = headline,
        explanation    = explanation,
        penalties      = penalties,
        all_options    = all_options,
    )
