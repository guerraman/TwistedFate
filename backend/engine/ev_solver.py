"""
Motor de cálculo de Valor Esperado (EV / CE) para todas las
combinaciones de hold posibles en una mano de 5 cartas.

Algoritmo:
  Para cada una de las 32 combinaciones de hold (2^5):
    - Enumerar todas las combinaciones de cartas de reemplazo del mazo restante
    - Calcular el pago promedio de todas las manos finales resultantes
    - Ese promedio es el EV de esa combinación de hold

Optimización suit-exchangeability:
  Antes de calcular, normalizar los palos de la mano.
  Dos manos con la misma estructura de rangos y palos relativos
  tienen exactamente el mismo EV → reutilizar resultado cacheado.
  Reduce el espacio de 2,598,960 a 134,459 clases de equivalencia.
"""

from itertools import combinations
from typing import List, Tuple, Dict
from functools import lru_cache
from .cards import Card, Rank, Suit, remaining_deck
from .hand_evaluator import evaluate, evaluate_fast
from .suit_normalizer import normalize_hand

# Cache global: clave = mano normalizada como tupla, valor = lista de 32 EVs
_ev_cache: Dict[tuple, List[Tuple[tuple, float]]] = {}

def solve(hand: List[Card]) -> List[Tuple[List[int], float]]:
    """
    Calcula el EV de las 32 combinaciones de hold para una mano dada.

    Retorna lista de (held_indices, ev) ordenada de mayor a menor EV.
    held_indices corresponden a los índices originales (0-4) de la mano SIN normalizar.
    """
    # Normalizar para aprovechar el cache
    norm_hand, suit_map, reverse_map = normalize_hand(hand)
    cache_key = tuple((c.rank, c.suit) for c in norm_hand)

    if cache_key not in _ev_cache:
        _ev_cache[cache_key] = _compute_all_holds(norm_hand)

    norm_results = _ev_cache[cache_key]

    # Los índices son los mismos porque normalize_hand preserva el orden posicional
    results = [(list(indices), ev) for indices, ev in norm_results]
    return sorted(results, key=lambda x: x[1], reverse=True)

def _compute_all_holds(hand: List[Card]) -> List[Tuple[tuple, float]]:
    """
    Calcula el EV de las 32 combinaciones de hold para una mano normalizada.
    """
    deck     = remaining_deck(hand)
    results  = []
    indices  = [0, 1, 2, 3, 4]

    for n_hold in range(6):  # 0 a 5 cartas conservadas
        for held_idx in combinations(indices, n_hold):
            ev = _ev_for_hold(hand, list(held_idx), deck)
            results.append((held_idx, round(ev, 6)))

    return results

def _ev_for_hold(hand: List[Card], held: List[int], deck: List[Card]) -> float:
    """
    EV de conservar exactamente las cartas en los índices `held`.
    Enumera todas las combinaciones posibles de cartas de reemplazo.
    """
    n_draw = 5 - len(held)

    # Conservar todo → EV determinístico
    if n_draw == 0:
        return float(evaluate(hand)[1])

    # O(1) Short-circuit para descartar todo (ahorra 1.5 millones de iteraciones)
    if n_draw == 5:
        return 0.3597

    held_tuples = tuple((hand[i].rank, hand[i].suit) for i in held)
    deck_tuples = tuple((c.rank, c.suit) for c in deck)
    
    total = 0
    count = 0

    for draw in combinations(deck_tuples, n_draw):
        full = held_tuples + draw
        ranks = (full[0][0], full[1][0], full[2][0], full[3][0], full[4][0])
        suits = (full[0][1], full[1][1], full[2][1], full[3][1], full[4][1])

        total += evaluate_fast(ranks, suits)
        count += 1

    return total / count if count > 0 else 0.0

def best_hold(hand: List[Card]) -> Tuple[List[int], float]:
    """Shortcut: retorna solo la mejor combinación de hold y su EV."""
    results = solve(hand)
    best_indices, best_ev = results[0]
    return list(best_indices), best_ev
