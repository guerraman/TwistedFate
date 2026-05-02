"""
Las penalty cards son cartas que, al ser descartadas,
reducen las probabilidades de completar ciertas manos objetivo
porque "contaminan" el mazo restante.

Ejemplos clásicos:
  - Tienes [J♠ Q♠ K♠ A♠] (4 a Royal Flush) + [10♥]
    La 10♥ es penalty card: si la descartamos, el mazo aún tiene
    las cuatro 10 disponibles → sin penalización.

  - Tienes [J♠ Q♠ K♠ A♠] (4 a Royal Flush) + [10♠]
    La 10♠ es CRÍTICA: es la única carta que completa el Royal Flush.
    Descartarla es imposible (ya la tienes). Esto indica que la mano
    ya TIENE el Royal Flush → evaluación trivial.

  - Tienes [J♠ Q♠ 2♥ 3♦ 4♣] y buscas conservar [J♠ Q♠]
    Las cartas 2♥ 3♦ 4♦ no son penalty para la pareja.
    Pero si tuvieras [J♠ Q♠ 10♥ K♦ 2♣]:
    10♥ y K♦ son penalty cards para el straight A-K-Q-J-10
    porque reducen las posibilidades de completarlo.

Tipos de penalizaciones implementadas:
  1. FLUSH PENALTY: carta del mismo palo que las cartas objetivo held
  2. STRAIGHT PENALTY (high): carta que bloquea un straight por arriba
  3. STRAIGHT PENALTY (low): carta que bloquea un straight por abajo
  4. ROYAL PENALTY: carta del mismo palo que las cartas a Royal Flush
"""

from typing import List, Dict, NamedTuple
from .cards import Card, Rank, Suit

class Penalty(NamedTuple):
    card_index: int       # índice en la mano original (0-4) de la carta penalizadora
    penalty_type: str     # "flush", "straight_high", "straight_low", "royal"
    severity: float       # impacto en EV (aproximado): 0.01 a 0.15
    description: str      # texto explicativo en español

def detect_penalties(
    hand: List[Card],
    held_indices: List[int]
) -> List[Penalty]:
    """
    Detecta penalty cards en las cartas NO conservadas (descartadas)
    que afectan la estrategia óptima de las cartas conservadas.
    """
    penalties: List[Penalty] = []
    held_cards    = [hand[i] for i in held_indices]
    discard_idx   = [i for i in range(5) if i not in held_indices]
    discard_cards = [hand[i] for i in discard_idx]

    held_suits  = [c.suit for c in held_cards]
    held_ranks  = sorted([c.rank for c in held_cards], reverse=True)

    for idx, card in zip(discard_idx, discard_cards):

        # FLUSH PENALTY: carta descartada tiene el mismo palo que las held
        # → reduce las cartas disponibles de ese palo en el mazo
        if len(held_cards) >= 2 and len(set(held_suits)) == 1:
            if card.suit == held_suits[0]:
                penalties.append(Penalty(
                    card_index=idx,
                    penalty_type="flush",
                    severity=0.04,
                    description=(
                        f"{card.label()} es del mismo palo ({card.suit.name}) que tus cartas conservadas. "
                        f"Al descartarla reduces las cartas de ese palo disponibles para completar el color."
                    )
                ))

        # STRAIGHT PENALTY: carta descartada bloquea completar una escalera
        if len(held_cards) >= 3:
            straight_penalty = _check_straight_penalty(held_ranks, card, idx)
            if straight_penalty:
                penalties.append(straight_penalty)

        # ROYAL PENALTY: carta descartada del mismo palo que 3+ cartas a Royal
        royal_suit = _dominant_suit(held_cards)
        if royal_suit is not None and card.suit == royal_suit:
            high_ranks = {Rank.TEN, Rank.JACK, Rank.QUEEN, Rank.KING, Rank.ACE}
            held_high  = sum(1 for c in held_cards if c.rank in high_ranks and c.suit == royal_suit)
            if held_high >= 3:
                penalties.append(Penalty(
                    card_index=idx,
                    penalty_type="royal",
                    severity=0.06,
                    description=(
                        f"{card.label()} es del mismo palo que tus cartas altas. "
                        f"Descartarla reduce las chances de completar una Royal Flush."
                    )
                ))

    return penalties

def _check_straight_penalty(
    held_ranks: List[Rank],
    discard_card: Card,
    discard_idx: int
) -> Penalty | None:
    """Detecta si la carta descartada penaliza una escalera en construcción."""
    if not held_ranks:
        return None

    rank = discard_card.rank
    min_held = min(held_ranks)
    max_held = max(held_ranks)

    # Carta que extiende la escalera por arriba
    if rank == max_held + 1:
        return Penalty(
            card_index=discard_idx,
            penalty_type="straight_high",
            severity=0.03,
            description=(
                f"{discard_card.label()} (valor {int(rank)}) conecta con tus cartas por arriba. "
                f"Descartarla reduce tus opciones de escalera."
            )
        )
    # Carta que extiende la escalera por abajo
    if rank == min_held - 1:
        return Penalty(
            card_index=discard_idx,
            penalty_type="straight_low",
            severity=0.03,
            description=(
                f"{discard_card.label()} (valor {int(rank)}) conecta con tus cartas por abajo. "
                f"Descartarla reduce tus opciones de escalera."
            )
        )
    return None

def _dominant_suit(cards: List[Card]) -> Suit | None:
    """Retorna el palo más frecuente si aparece 2+ veces, si no None."""
    from collections import Counter
    if not cards:
        return None
    counts = Counter(c.suit for c in cards)
    most_common, freq = counts.most_common(1)[0]
    return most_common if freq >= 2 else None

def ev_penalty_adjustment(
    base_ev: float,
    penalties: List[Penalty]
) -> float:
    """
    Aplica un ajuste de EV basado en las penalizaciones detectadas.
    NOTA: El ajuste real ya está incorporado en el EV calculado por ev_solver.py
    porque enumera combinaciones exactas. Esta función es solo para
    mostrar al usuario el IMPACTO ESTIMADO de cada penalización.
    """
    total_severity = sum(p.severity for p in penalties)
    return base_ev - total_severity
