from typing import List, Tuple
from collections import Counter
from .cards import Card, Rank, Suit

# Nombre canónico → pago base por crédito (tabla 9/6 Full Pay)
PAY_TABLE: dict[str, int] = {
    "Royal Flush":     800,
    "Straight Flush":   50,
    "Four of a Kind":   25,
    "Full House":        9,
    "Flush":             6,
    "Straight":          4,
    "Three of a Kind":   3,
    "Two Pair":          2,
    "Jacks or Better":   1,
    "No Win":            0,
}

# Orden para mostrar en UI (de mejor a peor)
HAND_ORDER = list(PAY_TABLE.keys())[:-1]

def evaluate(cards: List[Card]) -> Tuple[str, int]:
    """
    Evalúa una mano de exactamente 5 cartas.
    Retorna (nombre_mano, pago_base_por_credito).
    """
    assert len(cards) == 5, "La mano debe tener exactamente 5 cartas"

    ranks  = sorted([c.rank for c in cards], reverse=True)
    suits  = [c.suit for c in cards]
    counts = Counter(ranks)
    freq   = sorted(counts.values(), reverse=True)

    flush    = len(set(suits)) == 1
    straight = _is_straight(ranks)
    royal    = flush and straight and ranks[0] == Rank.ACE and ranks[1] == Rank.KING

    if royal:                            return ("Royal Flush",    800)
    if straight and flush:               return ("Straight Flush",  50)
    if freq[0] == 4:                     return ("Four of a Kind",  25)
    if freq[0] == 3 and freq[1] == 2:   return ("Full House",       9)
    if flush:                            return ("Flush",            6)
    if straight:                         return ("Straight",         4)
    if freq[0] == 3:                     return ("Three of a Kind",  3)
    if freq[0] == 2 and freq[1] == 2:   return ("Two Pair",         2)
    if freq[0] == 2:
        pair_rank = next(r for r, c in counts.items() if c == 2)
        if pair_rank >= Rank.JACK:       return ("Jacks or Better",  1)
    return ("No Win", 0)

def final_payout(hand_name: str, bet: int) -> int:
    """Pago final con bonus Royal Flush en apuesta máxima."""
    if hand_name == "Royal Flush" and bet == 5:
        return 4000
    return PAY_TABLE.get(hand_name, 0) * bet

def _is_straight(ranks: List[Rank]) -> bool:
    unique = sorted(set(ranks), reverse=True)
    if len(unique) != 5:
        return False
    # Escalera normal
    if unique[0] - unique[4] == 4:
        return True
    # Rueda: A-2-3-4-5
    if unique == [Rank.ACE, Rank.FIVE, Rank.FOUR, Rank.THREE, Rank.TWO]:
        return True
    return False

def evaluate_fast(ranks: tuple, suits: tuple) -> int:
    """Versión extremadamente rápida de evaluate que opera sobre tuplas de enteros."""
    counts = [0] * 15
    for r in ranks:
        counts[r] += 1
    
    f0 = 0
    f1 = 0
    for c in counts:
        if c > f0:
            f1 = f0
            f0 = c
        elif c > f1:
            f1 = c
            
    flush = (suits[0] == suits[1] == suits[2] == suits[3] == suits[4])
    
    if f0 == 4: return 25
    if f0 == 3 and f1 == 2: return 9
    
    straight = False
    max_r = 0
    min_r = 15
    if f0 == 1:
        for r in ranks:
            if r < min_r: min_r = r
            if r > max_r: max_r = r
            
        if max_r - min_r == 4:
            straight = True
        elif max_r == 14 and counts[2] and counts[3] and counts[4] and counts[5]:
            straight = True

    if straight and flush:
        if max_r == 14 and min_r == 10:
            return 800
        return 50
        
    if flush: return 6
    if straight: return 4
    if f0 == 3: return 3
    if f0 == 2 and f1 == 2: return 2
    if f0 == 2:
        if counts[11] == 2 or counts[12] == 2 or counts[13] == 2 or counts[14] == 2:
            return 1
    return 0
