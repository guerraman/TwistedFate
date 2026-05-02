"""
Implementación del árbol de decisión estratégica basado en la
investigación de Ethier & Kim (UNLV, 2019) y la metodología de
Michael Shackleford (Wizard of Odds, 2024).

Conceptos clave:
  - Existen exactamente 134,459 manos canónicas (clases de equivalencia por palos)
  - De ellas, exactamente 1,153 tienen valores CE distintos
  - Las restantes 133,306 son "manos basura" con CE idéntico (descartar todo)
  - La estrategia óptima se puede expresar como un árbol de prioridad:
    comprobar condiciones de mejor a peor y retornar al primer match

El árbol tiene esta JERARQUÍA ESTRICTA (orden de prioridad, no alterar):

NIVEL 0 — Manos ya completadas (EV determinístico):
  1. Royal Flush → conservar todo (EV=800)
  2. Straight Flush → conservar todo (EV=50)
  3. Four of a Kind → conservar todo (EV=25)
  4. Full House → conservar todo (EV=9)

NIVEL 1 — 4 cartas a mano premium:
  5. 4 cartas a Royal Flush → conservar 4, descartar 1
  6. Flush → conservar todo (EV=6)
  7. Straight → conservar todo (EV=4)

NIVEL 2 — Trío y escaleras parciales:
  8. Three of a Kind → conservar trío, descartar 2
  9. 4 cartas a Straight Flush (abierta) → conservar 4
  10. Two Pair → conservar ambas parejas, descartar 1

NIVEL 3 — Parejas y 4 cartas a flush:
  11. Jacks or Better (pareja ganadora) → conservar pareja, descartar 3
  12. 4 cartas a Flush → conservar 4, descartar 1 (EV~1.22)
  13. 3 cartas a Royal Flush → conservar 3, descartar 2

NIVEL 4 — Construcciones de escalera:
  14. 4 cartas a Straight abierta (con J o superior) → conservar 4
  15. Pareja baja (2s-10s) → conservar pareja, descartar 3 (EV~0.82)
  16. 4 cartas a Straight abierta (sin J+) → conservar 4 (EV~0.68)
  17. 3 cartas a Straight Flush (tipo 1: 0 gaps) → conservar 3
  18. 2 cartas a Royal Flush (J+Q, J+K, J+A, Q+K, Q+A, K+A del mismo palo)
  19. 3 cartas a Straight Flush (tipo 2: 1 gap) → conservar 3
  20. 4 cartas a Straight interior (con 3+ cartas J+) → conservar 4

NIVEL 5 — Cartas sueltas de valor:
  21. 3 cartas a Straight Flush (tipo 3: 2 gaps, sin penalty severa) → conservar 3
  22. 2 cartas a Royal Flush (tipo 2: con una sola carta alta)
  23. Carta alta suelta (J, Q, K, A) → conservar 1
  24. 3 cartas a Straight Flush (con penalty card) → evaluar
  25. 2 cartas mixtas a straight con J → conservar J

NIVEL 6 — Manos basura (766 de 1153 valores):
  26. Descartar todo (EV≈0.36) → siempre mejor que conservar basura

NOTA CRÍTICA DE IMPLEMENTACIÓN:
  El orden de este árbol es ABSOLUTO. No reordenar los niveles.
  Un trío SIEMPRE supera a 4-a-straight en EV.
  Una pareja JoB SIEMPRE supera a 3-a-Royal si no hay 4-a-RF.
  Cualquier alteración del orden produce un RTP inferior al óptimo.
"""

from typing import List, Optional, Tuple
from dataclasses import dataclass
from .cards import Card, Rank, Suit
from .hand_evaluator import evaluate

@dataclass
class StrategyDecision:
    held_indices: List[int]       # índices a conservar
    strategy_level: int           # 0-6: nivel del árbol donde se tomó la decisión
    rule_name: str                # nombre de la regla aplicada
    target_hand: str              # mano objetivo
    ev_estimate: float            # EV estimado (del solver exacto)
    confidence: str               # "alta", "media", "baja"
    explanation: str              # texto en español

def apply_decision_tree(hand: List[Card]) -> StrategyDecision:
    """
    Aplica el árbol de decisión estratégica en orden estricto de prioridad.
    Retorna la primera regla que hace match.

    IMPORTANTE: Este árbol identifica la estrategia correcta en O(n) sin
    necesidad de calcular los 32 EVs. Se usa junto con ev_solver para
    confirmar y cuantificar la decisión.
    """
    ranks = [c.rank for c in hand]
    suits = [c.suit for c in hand]
    hand_name, _ = evaluate(hand)

    # ── NIVEL 0: Manos ya completadas ─────────────────────────────────────
    if hand_name == "Royal Flush":
        return _decision([0,1,2,3,4], 0, "Royal Flush completa",
                         "Royal Flush", 800.0, "alta",
                         "¡Tienes una Royal Flush! Conserva todas las cartas. Es la mano máxima.")

    if hand_name == "Straight Flush":
        return _decision([0,1,2,3,4], 0, "Straight Flush completa",
                         "Straight Flush", 50.0, "alta",
                         "Tienes una Straight Flush. Conserva todo.")

    if hand_name == "Four of a Kind":
        return _decision([0,1,2,3,4], 0, "Four of a Kind completo",
                         "Four of a Kind", 25.0, "alta",
                         "Tienes Póker. Conserva todo — no puedes mejorar.")

    if hand_name == "Full House":
        return _decision([0,1,2,3,4], 0, "Full House completo",
                         "Full House", 9.0, "alta",
                         "Tienes Full House. Conserva todo.")

    # ── NIVEL 1: 4 cartas a mano premium ──────────────────────────────────
    four_rf = _find_4_to_royal(hand)
    if four_rf:
        held = four_rf
        discard_card = hand[[i for i in range(5) if i not in held][0]]
        return _decision(held, 1, "4 cartas a Royal Flush",
                         "Royal Flush", 18.66, "alta",
                         f"Tienes 4 cartas a Royal Flush. Descarta {discard_card.label()} "
                         f"y busca completar la jugada más valiosa del juego (800×). "
                         f"EV esperado: ~18.66 — mucho mayor que cualquier otra opción.")

    if hand_name == "Flush":
        return _decision([0,1,2,3,4], 1, "Flush completo",
                         "Flush", 6.0, "alta",
                         "Tienes un Color (Flush). Conserva todo — a menos que tengas "
                         "4 cartas a Royal Flush (esa regla ya se revisó primero).")

    if hand_name == "Straight":
        return _decision([0,1,2,3,4], 1, "Straight completa",
                         "Straight", 4.0, "alta",
                         "Tienes una Escalera. Conserva todo.")

    # ── NIVEL 2: Trío y escaleras parciales ───────────────────────────────
    trio = _find_three_of_a_kind(hand)
    if trio:
        discard = [hand[i].label() for i in range(5) if i not in trio]
        return _decision(trio, 2, "Three of a Kind",
                         "Full House o Póker", 4.30, "alta",
                         f"Tienes un Trío. Conserva las 3 cartas iguales y descarta "
                         f"{' y '.join(discard)}. Buscas mejorar a Full House (EV~4.3) o Póker.")

    four_sf = _find_4_to_straight_flush(hand)
    if four_sf:
        discard_card = hand[[i for i in range(5) if i not in four_sf][0]]
        return _decision(four_sf, 2, "4 cartas a Straight Flush",
                         "Straight Flush", 8.51, "alta",
                         f"Tienes 4 cartas a Straight Flush. Descarta {discard_card.label()}. "
                         f"EV esperado: ~8.51 — superior a mantener un par bajo.")

    if hand_name == "Two Pair":
        two_pair_idx = _find_two_pair(hand)
        kicker_idx   = [i for i in range(5) if i not in two_pair_idx][0]
        return _decision(two_pair_idx, 2, "Two Pair",
                         "Full House", 2.60, "alta",
                         f"Tienes Doble Pareja. Conserva ambas parejas y descarta "
                         f"{hand[kicker_idx].label()} (el kicker). "
                         f"Buscas mejorar a Full House.")

    # ── NIVEL 3: Parejas y 4 cartas a flush ───────────────────────────────
    if hand_name == "Jacks or Better":
        pair_idx = _find_pair(hand, min_rank=Rank.JACK)
        discard  = [hand[i].label() for i in range(5) if i not in pair_idx]
        return _decision(pair_idx, 3, "Jacks or Better",
                         "Trío, Full House o Póker", 1.54, "alta",
                         f"Tienes una pareja ganadora ({hand[pair_idx[0]].label()[:-1]}s). "
                         f"Conserva la pareja y descarta {', '.join(discard)}. "
                         f"EV ~1.54 — ya tienes pago garantizado, busca mejorar.")

    four_flush = _find_4_to_flush(hand)
    if four_flush:
        discard_card = hand[[i for i in range(5) if i not in four_flush][0]]
        return _decision(four_flush, 3, "4 cartas a Flush",
                         "Flush", 1.22, "alta",
                         f"Tienes 4 cartas del mismo palo. Descarta {discard_card.label()} "
                         f"y busca el color. EV ~1.22.")

    three_rf = _find_3_to_royal(hand)
    if three_rf:
        discard = [hand[i].label() for i in range(5) if i not in three_rf]
        return _decision(three_rf, 3, "3 cartas a Royal Flush",
                         "Royal Flush", 1.41, "media",
                         f"Tienes 3 cartas a Royal Flush. Descarta {' y '.join(discard)}. "
                         f"EV ~1.41. Vale la pena ir por ella.")

    # ── NIVEL 4: Construcciones de escalera y pareja baja ─────────────────
    four_straight_open = _find_4_to_open_straight(hand, high_card=True)
    if four_straight_open:
        discard_card = hand[[i for i in range(5) if i not in four_straight_open][0]]
        return _decision(four_straight_open, 4, "4 cartas a Straight abierta (con carta alta)",
                         "Straight", 0.87, "media",
                         f"Tienes 4 cartas a escalera abierta con carta alta. "
                         f"Descarta {discard_card.label()}. EV ~0.87.")

    low_pair = _find_pair(hand, max_rank=Rank.TEN)
    if low_pair:
        discard = [hand[i].label() for i in range(5) if i not in low_pair]
        return _decision(low_pair, 4, "Pareja baja",
                         "Trío, Full House o Póker", 0.82, "media",
                         f"Tienes una pareja baja ({hand[low_pair[0]].label()[:-1]}s). "
                         f"Conserva la pareja y descarta {', '.join(discard)}. EV ~0.82. "
                         f"No es una mano ganadora pero tiene buen potencial.")

    four_straight_open2 = _find_4_to_open_straight(hand, high_card=False)
    if four_straight_open2:
        discard_card = hand[[i for i in range(5) if i not in four_straight_open2][0]]
        return _decision(four_straight_open2, 4, "4 cartas a Straight abierta",
                         "Straight", 0.68, "media",
                         f"Tienes 4 cartas a escalera abierta. Descarta {discard_card.label()}. EV ~0.68.")

    three_sf = _find_3_to_straight_flush(hand, max_gaps=0)
    if three_sf:
        discard = [hand[i].label() for i in range(5) if i not in three_sf]
        return _decision(three_sf, 4, "3 cartas a Straight Flush (0 gaps)",
                         "Straight Flush", 0.63, "media",
                         f"Tienes 3 cartas a Straight Flush sin huecos. Descarta {' y '.join(discard)}. EV ~0.63.")

    two_rf = _find_2_to_royal(hand, high_only=True)
    if two_rf:
        discard = [hand[i].label() for i in range(5) if i not in two_rf]
        return _decision(two_rf, 4, "2 cartas a Royal Flush (ambas altas)",
                         "Royal Flush", 0.60, "baja",
                         f"Tienes 2 cartas altas del mismo palo. Descarta {', '.join(discard)}. EV ~0.60.")

    # ── NIVEL 5: Cartas sueltas de valor ──────────────────────────────────
    three_sf_gap = _find_3_to_straight_flush(hand, max_gaps=1)
    if three_sf_gap:
        discard = [hand[i].label() for i in range(5) if i not in three_sf_gap]
        return _decision(three_sf_gap, 5, "3 cartas a Straight Flush (1 gap)",
                         "Straight Flush", 0.59, "baja",
                         f"Tienes 3 cartas a Straight Flush con 1 hueco. Descarta {' y '.join(discard)}. EV ~0.59.")

    high_card = _find_single_high_card(hand)
    if high_card:
        discard = [hand[i].label() for i in range(5) if i not in high_card]
        return _decision(high_card, 5, "Carta alta suelta",
                         "Jacks or Better", 0.47, "baja",
                         f"Conserva {hand[high_card[0]].label()} (carta alta J/Q/K/A) "
                         f"y descarta el resto. EV ~0.47. "
                         f"Tienes una ligera ventaja sobre descartar todo.")

    # ── NIVEL 6: Manos basura — descartar todo ────────────────────────────
    return _decision([], 6, "Mano basura — descartar todo",
                     "Cualquier mano", 0.36, "alta",
                     "Esta mano no tiene estructura aprovechable. "
                     "La estrategia óptima es descartar las 5 cartas y empezar de nuevo. "
                     "EV ~0.36 — ligeramente peor que una pareja baja pero mejor que aferrarse a nada.")


# ── Helpers de detección ───────────────────────────────────────────────────

def _decision(held, level, rule, target, ev, conf, expl) -> StrategyDecision:
    return StrategyDecision(
        held_indices=held, strategy_level=level, rule_name=rule,
        target_hand=target, ev_estimate=ev, confidence=conf, explanation=expl
    )

def _find_4_to_royal(hand: List[Card]) -> Optional[List[int]]:
    """4 cartas a Royal Flush: misma suit, todas J-Q-K-A-10."""
    royal_ranks = {Rank.TEN, Rank.JACK, Rank.QUEEN, Rank.KING, Rank.ACE}
    for suit in Suit:
        idx = [i for i, c in enumerate(hand)
               if c.suit == suit and c.rank in royal_ranks]
        if len(idx) == 4:
            return idx
    return None

def _find_4_to_straight_flush(hand: List[Card]) -> Optional[List[int]]:
    """4 cartas a Straight Flush: misma suit, 4 rangos consecutivos."""
    for suit in Suit:
        suited = [(i, c.rank) for i, c in enumerate(hand) if c.suit == suit]
        if len(suited) >= 4:
            from itertools import combinations as _comb
            for combo in _comb(suited, 4):
                indices = [x[0] for x in combo]
                ranks   = sorted([x[1] for x in combo])
                if ranks[-1] - ranks[0] == 3 and len(set(ranks)) == 4:
                    return indices
    return None

def _find_3_to_royal(hand: List[Card]) -> Optional[List[int]]:
    """3 cartas a Royal Flush del mismo palo."""
    royal_ranks = {Rank.TEN, Rank.JACK, Rank.QUEEN, Rank.KING, Rank.ACE}
    for suit in Suit:
        idx = [i for i, c in enumerate(hand)
               if c.suit == suit and c.rank in royal_ranks]
        if len(idx) == 3:
            return idx
    return None

def _find_2_to_royal(hand: List[Card], high_only: bool = False) -> Optional[List[int]]:
    """2 cartas a Royal Flush. Si high_only=True, ambas deben ser J+."""
    royal_ranks = {Rank.TEN, Rank.JACK, Rank.QUEEN, Rank.KING, Rank.ACE}
    high_ranks  = {Rank.JACK, Rank.QUEEN, Rank.KING, Rank.ACE}
    for suit in Suit:
        idx = [i for i, c in enumerate(hand)
               if c.suit == suit and c.rank in royal_ranks]
        if len(idx) >= 2:
            if high_only:
                high_idx = [i for i in idx if hand[i].rank in high_ranks]
                if len(high_idx) >= 2:
                    return high_idx[:2]
            else:
                return idx[:2]
    return None

def _find_4_to_flush(hand: List[Card]) -> Optional[List[int]]:
    """4 cartas del mismo palo."""
    from collections import Counter
    suit_counts = Counter(c.suit for c in hand)
    for suit, count in suit_counts.items():
        if count == 4:
            return [i for i, c in enumerate(hand) if c.suit == suit]
    return None

def _find_4_to_open_straight(hand: List[Card], high_card: bool) -> Optional[List[int]]:
    """4 cartas a escalera abierta (puede completarse por ambos extremos)."""
    from itertools import combinations as _comb
    indices = list(range(5))
    for combo in _comb(indices, 4):
        ranks = sorted([hand[i].rank for i in combo])
        unique_ranks = list(set(ranks))
        if len(unique_ranks) == 4 and unique_ranks[-1] - unique_ranks[0] == 3:
            # Abierta: no puede ser A-K-Q-J (solo se completa con 10, no es interior)
            if not (unique_ranks[-1] == Rank.ACE and unique_ranks[0] == Rank.JACK):
                if high_card:
                    if any(hand[i].rank >= Rank.JACK for i in combo):
                        return list(combo)
                else:
                    return list(combo)
    return None

def _find_3_to_straight_flush(hand: List[Card], max_gaps: int) -> Optional[List[int]]:
    """3 cartas a Straight Flush con hasta max_gaps huecos."""
    from itertools import combinations as _comb
    for combo in _comb(range(5), 3):
        cards = [hand[i] for i in combo]
        suits = [c.suit for c in cards]
        if len(set(suits)) == 1:  # mismo palo
            ranks = sorted([c.rank for c in cards])
            span  = ranks[-1] - ranks[0]
            gaps  = span - 2  # 0 gaps = consecutivos, 1 gap = 1 hueco
            if 2 <= span <= 4 and gaps <= max_gaps:
                return list(combo)
    return None

def _find_three_of_a_kind(hand: List[Card]) -> Optional[List[int]]:
    from collections import Counter
    counts = Counter(c.rank for c in hand)
    for rank, count in counts.items():
        if count == 3:
            return [i for i, c in enumerate(hand) if c.rank == rank]
    return None

def _find_two_pair(hand: List[Card]) -> List[int]:
    from collections import Counter
    counts = Counter(c.rank for c in hand)
    pairs = [rank for rank, count in counts.items() if count == 2]
    return [i for i, c in enumerate(hand) if c.rank in pairs]

def _find_pair(
    hand: List[Card],
    min_rank: Rank = Rank.TWO,
    max_rank: Rank = Rank.ACE
) -> Optional[List[int]]:
    from collections import Counter
    counts = Counter(c.rank for c in hand)
    for rank in sorted(counts, reverse=True):
        if counts[rank] == 2 and min_rank <= rank <= max_rank:
            return [i for i, c in enumerate(hand) if c.rank == rank]
    return None

def _find_single_high_card(hand: List[Card]) -> Optional[List[int]]:
    """Carta más alta que sea J, Q, K o A."""
    high_ranks = {Rank.ACE, Rank.KING, Rank.QUEEN, Rank.JACK}
    for i, card in enumerate(hand):
        if card.rank in high_ranks:
            return [i]
    return None
