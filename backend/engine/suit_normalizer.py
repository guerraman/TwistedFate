"""
Implementa el principio de suit exchangeability:
dos manos que difieren solo en la asignación de palos (sin cambiar
qué cartas son del mismo palo entre sí) tienen el mismo EV óptimo.

Normalización canónica:
  Asignar palos en orden de primera aparición al recorrer las cartas.
  Primera palo vista → CLUBS (0)
  Segunda palo vista → DIAMONDS (1)
  etc.

Ejemplo:
  Mano original: [J♠, J♥, K♦, 7♣, 3♠]
  Palos en orden de aparición: ♠, ♥, ♦, ♣
  Mapeo: ♠→0(♣), ♥→1(♦), ♦→2(♥), ♣→3(♠)
  Mano normalizada: [J♣, J♦, K♥, 7♠, 3♣]

Resultado: 2,598,960 manos → 134,459 clases de equivalencia.
"""

from typing import List, Tuple, Dict
from .cards import Card, Rank, Suit

def normalize_hand(
    hand: List[Card]
) -> Tuple[List[Card], Dict[Suit, Suit], Dict[Suit, Suit]]:
    """
    Normaliza los palos de una mano a forma canónica.

    Retorna:
        normalized_hand: mano con palos canónicos
        suit_map: {palo_original → palo_canónico}
        reverse_map: {palo_canónico → palo_original}
    """
    suit_map: Dict[Suit, Suit] = {}
    next_suit = 0
    normalized = []

    for card in hand:
        if card.suit not in suit_map:
            suit_map[card.suit] = Suit(next_suit)
            next_suit += 1
        normalized.append(Card(rank=card.rank, suit=suit_map[card.suit]))

    reverse_map = {v: k for k, v in suit_map.items()}
    return normalized, suit_map, reverse_map
