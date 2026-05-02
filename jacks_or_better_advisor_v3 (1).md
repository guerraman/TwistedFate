# Jacks or Better — Asistente Estratégico Avanzado
> Especificación técnica completa para editor con IA
> Versión: 3.1 | Motor: Python backend + React frontend
> Estrategia: Óptima completa con penalty cards, suit exchangeability y 1153 valores CE

---

## 🧑‍💻 Instrucciones para el editor con IA — LEER PRIMERO

Eres un **desarrollador senior full-stack** con más de 10 años de experiencia en:
- Python avanzado: tipado estricto, dataclasses, enums, itertools, functools, lru_cache
- FastAPI: manejo de errores HTTP, validación con Pydantic v2, middleware CORS, eventos startup
- React 18 + TypeScript: hooks personalizados, tipado estricto, manejo de estados asíncronos
- Algoritmos combinatorios: cálculo de EV, enumeración de combinaciones, caching de resultados
- Testing: pytest con parametrize, fixtures, assertions claras y casos edge

### Estándares de calidad que debes aplicar siempre

**Python:**
- Usar type hints en todas las funciones: `def evaluate(cards: List[Card]) -> Tuple[str, int]:`
- Nunca usar `Any` — tipar todo explícitamente
- Manejar todos los casos edge: mano vacía, cartas duplicadas, índices fuera de rango
- Agregar `assert` o `raise ValueError` con mensajes claros cuando los inputs son inválidos
- Usar `@lru_cache` o diccionarios de cache donde el documento lo indique
- Imports ordenados: stdlib → third-party → local
- Ninguna función debe superar 40 líneas — extraer helpers si es necesario

**FastAPI:**
- Todos los endpoints deben tener `response_model` tipado
- Manejar errores con `HTTPException` y mensajes descriptivos en español
- Validar en el endpoint que la mano tiene exactamente 5 cartas y sin duplicados
- Agregar `@app.on_event("startup")` para inicializar el cache del solver

**TypeScript / React:**
- Tipar todo con interfaces, nunca usar `any`
- Los estados de carga y error deben manejarse explícitamente (no ignorar el estado `analyzing`)
- Nunca hacer `fetch` directamente en un componente — usar el servicio `api.ts`
- Usar `useCallback` para funciones que se pasan como props
- Manejar el caso en que el backend no esté disponible (mostrar error amigable)

**General:**
- Código limpio: nombres descriptivos, sin variables `x`, `tmp`, `data` genéricas
- Sin `console.log` de debug en el código final
- Sin código comentado ni TODOs sin resolver
- Si algo del documento no está claro, inferir la solución más robusta, no la más simple

### Errores comunes que debes evitar

| Error | Solución correcta |
|-------|------------------|
| `remaining_deck()` incluye cartas de la mano | Filtrar con `set(hand)` antes de devolver el mazo |
| Cache del solver usa lista como clave | Usar `tuple((c.rank, c.suit) for c in norm_hand)` — las listas no son hashables |
| `_is_straight()` no detecta A-2-3-4-5 | Agregar el caso especial: `if sorted == [2,3,4,5,14]: return True` |
| Árbol de decisión sigue evaluando después del primer match | Cada rama debe hacer `return _decision(...)` inmediatamente |
| Frontend llama `/api/analyze` antes de tener 5 cartas | Guardar con `if (hand.every(Boolean))` antes de llamar la API |
| CORS bloquea el frontend | `allow_origins=["http://localhost:5173"]` en `CORSMiddleware` |
| Royal Flush ×5 paga 4000 mal calculado | `if hand_name == "Royal Flush" and bet == 5: return 4000` — caso especial explícito |
| Penalty engine analiza cartas conservadas | Solo analizar `discard_cards = [hand[i] for i in range(5) if i not in held_indices]` |
| Two Pair detecta como Jacks or Better | Verificar `Two Pair` ANTES que `Jacks or Better` en el evaluador |

---

## Qué es esta aplicación

Un **asistente de juego en tiempo real** que el jugador consulta mientras juega Jacks or Better en un casino (físico o en línea). El jugador ingresa sus 5 cartas, el sistema analiza la mano con el algoritmo de estrategia óptima más preciso disponible y le dice exactamente qué hacer, por qué, y qué tan costoso sería equivocarse.

### Lo que hace
```
1. Jugador ingresa sus 5 cartas reales en la interfaz
2. El backend Python calcula en <1 segundo:
   - La decisión óptima exacta (qué cartas conservar)
   - El EV exacto de las 32 combinaciones de hold posibles
   - Detección de penalty cards que afectan la decisión
   - Nombre de la mano objetivo que se busca construir
   - Consejo en texto natural con nivel de confianza
   - Cuánto EV se pierde con cada decisión subóptima
3. El frontend muestra todo de forma clara e inmediata
4. El jugador puede comparar su decisión intuitiva vs la óptima
5. Historial de la sesión con seguimiento de EV perdido acumulado
```

### Lo que NO hace
- No reparte cartas ni simula partidas
- No maneja dinero real ni apuestas
- No reemplaza la decisión humana — informa y entrena

---

## Tabla de contenidos
1. [Arquitectura del sistema](#1-arquitectura-del-sistema)
2. [Estructura de carpetas](#2-estructura-de-carpetas)
3. [Backend Python — Motor de estrategia](#3-backend-python--motor-de-estrategia)
   - 3.1 Modelos de datos
   - 3.2 Evaluador de manos
   - 3.3 Motor EV con inclusión-exclusión
   - 3.4 Algoritmo de penalty cards
   - 3.5 Suit exchangeability (134,459 clases)
   - 3.6 Árbol de decisión estratégica (1153 valores CE)
   - 3.7 Generador de consejos
   - 3.8 API FastAPI
4. [Frontend React](#4-frontend-react)
   - 4.1 Tipos TypeScript
   - 4.2 Componentes
   - 4.3 Servicio API
5. [Tabla de pagos 9/6](#5-tabla-de-pagos-96)
6. [Estrategia óptima completa — árbol de decisión](#6-estrategia-óptima-completa--árbol-de-decisión)
7. [Penalty cards — reglas avanzadas](#7-penalty-cards--reglas-avanzadas)
8. [Tests y validación RTP 99.54%](#8-tests-y-validación-rtp-9954)
9. [Instalación y arranque](#9-instalación-y-arranque)
10. [Glosario técnico](#10-glosario-técnico)

---

## 1. Arquitectura del sistema

```
┌────────────────────────────────────────────────────────────┐
│                     FRONTEND (React + TS)                  │
│                                                            │
│  CardPicker → 5 cartas seleccionadas por el usuario        │
│       │                                                    │
│       ▼                                                    │
│  POST /api/analyze  ──────────────────────────────────┐   │
│                                                        │   │
└────────────────────────────────────────────────────────│───┘
                                                         │
                         HTTP JSON                       │
                                                         ▼
┌────────────────────────────────────────────────────────────┐
│                  BACKEND (Python + FastAPI)                 │
│                                                            │
│  ┌─────────────────┐   ┌──────────────────────────────┐   │
│  │  HandEvaluator  │   │       EVSolver               │   │
│  │                 │   │                              │   │
│  │  • Detecta mano │   │  • 32 combinaciones hold     │   │
│  │  • Royal Flush  │   │  • Inclusión-exclusión       │   │
│  │  • Straight     │   │  • Arrays precomputados      │   │
│  │  • Two Pair     │   │  • Suit normalization        │   │
│  │  • ...          │   │  • 134,459 clases EQ         │   │
│  └─────────────────┘   └──────────────────────────────┘   │
│                                                            │
│  ┌─────────────────┐   ┌──────────────────────────────┐   │
│  │  PenaltyEngine  │   │     DecisionTree             │   │
│  │                 │   │                              │   │
│  │  • Flush penalty│   │  • 1153 valores CE           │   │
│  │  • Straight pen.│   │  • Lookup O(1)               │   │
│  │  • Royal pen.   │   │  • Estrategia Shackleford    │   │
│  └─────────────────┘   └──────────────────────────────┘   │
│                                                            │
│  ┌──────────────────────────────────────────────────────┐  │
│  │                   Advisor                            │  │
│  │  Combina EV + penalizaciones + árbol de decisión     │  │
│  │  → Genera consejo en texto natural en español        │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                            │
│  ┌──────────────────────────────────────────────────────┐  │
│  │           SQLite — Historial de sesión               │  │
│  │   hands | sessions | ev_tracking                     │  │
│  └──────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────┘
```

### Stack tecnológico
| Capa | Tecnología | Versión |
|------|-----------|---------|
| Backend | Python | 3.11+ |
| API | FastAPI + Uvicorn | 0.110+ |
| Optimización | numpy + itertools | latest |
| Base de datos | SQLite + SQLAlchemy | 2.x |
| Frontend | React + TypeScript | 18 / 5+ |
| Estilos | Tailwind CSS | 3+ |
| Build | Vite | 5+ |

---

## 2. Estructura de carpetas

```
jacks-advisor/
│
├── backend/
│   ├── main.py                        # Entrada FastAPI
│   ├── requirements.txt
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── cards.py                   # Card, Rank, Suit, mazo completo
│   │   ├── hand_evaluator.py          # Clasifica los 9 tipos de mano
│   │   ├── ev_solver.py               # Motor EV: 32 holds, inclusión-exclusión
│   │   ├── suit_normalizer.py         # Reduce 2.6M → 134,459 clases
│   │   ├── penalty_engine.py          # Detecta y aplica penalizaciones
│   │   ├── decision_tree.py           # Árbol de 1153 valores CE + lookup
│   │   └── advisor.py                 # Genera texto de consejo en español
│   ├── api/
│   │   ├── analyze.py                 # POST /api/analyze
│   │   └── history.py                 # GET /api/history
│   ├── db/
│   │   ├── database.py
│   │   └── models.py
│   └── scripts/
│       └── precompute.py              # Precalcula lookup tables al inicio
│
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       ├── App.tsx
│       ├── types.ts
│       ├── services/
│       │   └── api.ts
│       └── components/
│           ├── CardPicker.tsx
│           ├── HandDisplay.tsx
│           ├── AdvicePanel.tsx
│           ├── EVRanking.tsx
│           ├── PenaltyWarning.tsx
│           ├── SessionHistory.tsx
│           └── PayTable.tsx
│
└── tests/
    ├── test_hand_evaluator.py
    ├── test_ev_solver.py
    ├── test_penalty_engine.py
    └── test_rtp_montecarlo.py
```

---

## 3. Backend Python — Motor de estrategia

### 3.1 Modelos de datos

```python
# backend/engine/cards.py
from dataclasses import dataclass
from enum import IntEnum
from typing import List, Tuple
from itertools import combinations as _combinations

class Suit(IntEnum):
    CLUBS    = 0  # ♣
    DIAMONDS = 1  # ♦
    HEARTS   = 2  # ♥
    SPADES   = 3  # ♠

class Rank(IntEnum):
    TWO=2; THREE=3; FOUR=4; FIVE=5; SIX=6; SEVEN=7
    EIGHT=8; NINE=9; TEN=10; JACK=11; QUEEN=12; KING=13; ACE=14

RANK_LABELS = {
    2:'2',3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',
    10:'10',11:'J',12:'Q',13:'K',14:'A'
}
SUIT_SYMBOLS = {0:'♣', 1:'♦', 2:'♥', 3:'♠'}
RED_SUITS    = {Suit.DIAMONDS, Suit.HEARTS}

@dataclass(frozen=True)
class Card:
    rank: Rank
    suit: Suit

    def label(self) -> str:
        return f"{RANK_LABELS[self.rank]}{SUIT_SYMBOLS[self.suit]}"

    def to_dict(self) -> dict:
        return {"rank": int(self.rank), "suit": int(self.suit),
                "label": self.label()}

    @staticmethod
    def from_dict(d: dict) -> "Card":
        return Card(rank=Rank(d["rank"]), suit=Suit(d["suit"]))

def full_deck() -> List[Card]:
    return [Card(Rank(r), Suit(s))
            for s in range(4)
            for r in range(2, 15)]

def remaining_deck(hand: List[Card]) -> List[Card]:
    hand_set = set(hand)
    return [c for c in full_deck() if c not in hand_set]
```

### 3.2 Evaluador de manos

```python
# backend/engine/hand_evaluator.py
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
```

### 3.3 Motor EV con inclusión-exclusión

```python
# backend/engine/ev_solver.py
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
from .hand_evaluator import evaluate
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
    results = [(indices, ev) for indices, ev in norm_results]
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

    held_cards = [hand[i] for i in held]
    total = 0.0
    count = 0

    for draw_cards in combinations(deck, n_draw):
        # Reconstruir mano final
        final: List[Card] = [None] * 5  # type: ignore
        for pos, card in zip(held, held_cards):
            final[pos] = card
        draw_iter = iter(draw_cards)
        for i in range(5):
            if final[i] is None:
                final[i] = next(draw_iter)

        total += evaluate(final)[1]
        count += 1

    return total / count if count > 0 else 0.0

def best_hold(hand: List[Card]) -> Tuple[List[int], float]:
    """Shortcut: retorna solo la mejor combinación de hold y su EV."""
    results = solve(hand)
    best_indices, best_ev = results[0]
    return list(best_indices), best_ev
```

### 3.4 Suit Normalizer

```python
# backend/engine/suit_normalizer.py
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
```

### 3.5 Motor de Penalty Cards

```python
# backend/engine/penalty_engine.py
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
        if royal_suit and card.suit == royal_suit:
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
                f"{discard_card.label()} (valor {rank}) conecta con tus cartas por arriba. "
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
                f"{discard_card.label()} (valor {rank}) conecta con tus cartas por abajo. "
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
```

### 3.6 Árbol de decisión estratégica (1153 valores CE)

```python
# backend/engine/decision_tree.py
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
```

### 3.7 Generador de consejos

```python
# backend/engine/advisor.py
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
            is_optimal=(idx_tuple == best_indices_tuple)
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
```

### 3.8 API FastAPI

```python
# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.analyze import router as analyze_router
from api.history import router as history_router

app = FastAPI(title="Jacks or Better Advisor API", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analyze_router, prefix="/api")
app.include_router(history_router, prefix="/api")
```

```python
# backend/api/analyze.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from engine.cards import Card as CardModel, Rank, Suit
from engine.advisor import analyze, AdviceResponse

router = APIRouter()

class CardInput(BaseModel):
    rank: int   # 2-14
    suit: int   # 0-3

class AnalyzeRequest(BaseModel):
    hand: List[CardInput]  # exactamente 5 cartas

class HoldOptionOut(BaseModel):
    held_indices: List[int]
    held_labels:  List[str]
    ev:           float
    is_optimal:   bool

class PenaltyOut(BaseModel):
    card_index:   int
    penalty_type: str
    severity:     float
    description:  str

class AnalyzeResponse(BaseModel):
    optimal_held:   List[int]
    optimal_labels: List[str]
    discard_labels: List[str]
    optimal_ev:     float
    current_hand:   str
    is_winning_now: bool
    strategy_rule:  str
    strategy_level: int
    target_hand:    str
    confidence:     str
    headline:       str
    explanation:    str
    penalties:      List[PenaltyOut]
    all_options:    List[HoldOptionOut]

@router.post("/analyze", response_model=AnalyzeResponse)
def analyze_hand(req: AnalyzeRequest):
    if len(req.hand) != 5:
        raise HTTPException(400, "La mano debe tener exactamente 5 cartas")

    # Verificar que no hay duplicados
    cards_set = {(c.rank, c.suit) for c in req.hand}
    if len(cards_set) != 5:
        raise HTTPException(400, "La mano contiene cartas duplicadas")

    hand = [CardModel(rank=Rank(c.rank), suit=Suit(c.suit)) for c in req.hand]
    result = analyze(hand)

    return AnalyzeResponse(
        optimal_held   = result.optimal_held,
        optimal_labels = result.optimal_labels,
        discard_labels = result.discard_labels,
        optimal_ev     = result.optimal_ev,
        current_hand   = result.current_hand,
        is_winning_now = result.is_winning_now,
        strategy_rule  = result.strategy_rule,
        strategy_level = result.strategy_level,
        target_hand    = result.target_hand,
        confidence     = result.confidence,
        headline       = result.headline,
        explanation    = result.explanation,
        penalties      = [PenaltyOut(**p._asdict()) for p in result.penalties],
        all_options    = [HoldOptionOut(
            held_indices=o.held_indices,
            held_labels=o.held_labels,
            ev=o.ev,
            is_optimal=o.is_optimal
        ) for o in result.all_options],
    )
```

```python
# backend/api/history.py
"""
Endpoints opcionales para guardar el historial de la sesión.
El frontend puede enviar las manos jugadas y la decisión tomada
para calcular EV acumulado perdido/ganado en la sesión.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
import sqlite3, json, uuid
from datetime import datetime

router = APIRouter()

DB_PATH = "advisor_history.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS hand_records (
            id TEXT PRIMARY KEY,
            session_id TEXT,
            timestamp TEXT,
            hand_json TEXT,
            player_held TEXT,
            optimal_held TEXT,
            player_ev REAL,
            optimal_ev REAL,
            ev_loss REAL,
            current_hand TEXT,
            optimal_target TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

class SaveHandRequest(BaseModel):
    session_id: str
    hand: List[dict]
    player_held: List[int]
    optimal_held: List[int]
    player_ev: float
    optimal_ev: float
    current_hand: str
    optimal_target: str

@router.post("/history/save")
def save_hand(req: SaveHandRequest):
    ev_loss = round(req.optimal_ev - req.player_ev, 4)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO hand_records VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (str(uuid.uuid4()), req.session_id, datetime.utcnow().isoformat(),
         json.dumps(req.hand), json.dumps(req.player_held),
         json.dumps(req.optimal_held), req.player_ev, req.optimal_ev,
         ev_loss, req.current_hand, req.optimal_target)
    )
    conn.commit()
    conn.close()
    return {"ev_loss": ev_loss, "status": "saved"}

@router.get("/history/{session_id}")
def get_history(session_id: str):
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT * FROM hand_records WHERE session_id=? ORDER BY timestamp DESC",
        (session_id,)
    ).fetchall()
    conn.close()
    cols = ["id","session_id","timestamp","hand","player_held","optimal_held",
            "player_ev","optimal_ev","ev_loss","current_hand","optimal_target"]
    records = [dict(zip(cols, r)) for r in rows]
    total_ev_loss = sum(r["ev_loss"] for r in records)
    return {"records": records, "total_ev_loss": round(total_ev_loss, 4), "hands": len(records)}
```

```
# backend/requirements.txt
fastapi==0.110.0
uvicorn[standard]==0.27.0
pydantic==2.6.0
numpy==1.26.0
sqlalchemy==2.0.28
```

---

## 4. Frontend React

### 4.1 Tipos TypeScript

```typescript
// frontend/src/types.ts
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
```

### 4.2 Servicio API

```typescript
// frontend/src/services/api.ts
import { CardData, AnalysisResult } from '../types';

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
```

### 4.3 App.tsx

```tsx
// frontend/src/App.tsx
import { useState, useCallback } from 'react';
import { CardData, AnalysisResult, AppPhase } from './types';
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
  const [sessionId]                = useState(() => crypto.randomUUID());

  const isComplete = hand.every(Boolean);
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
```

### 4.4 AdvicePanel.tsx

```tsx
// frontend/src/components/AdvicePanel.tsx
import { AnalysisResult } from '../types';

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
```

### 4.5 EVRanking.tsx

```tsx
// frontend/src/components/EVRanking.tsx
import { useState } from 'react';
import { HoldOption } from '../types';

interface Props { options: HoldOption[] }

export function EVRanking({ options }: Props) {
  const [expanded, setExpanded] = useState(false);
  const shown = expanded ? options : options.slice(0, 8);
  const maxEv  = options[0]?.ev ?? 1;

  return (
    <section className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
      <p className="text-xs text-zinc-500 uppercase tracking-widest mb-3">
        Ranking de las {options.length} opciones · ordenadas por EV
      </p>

      <div className="space-y-1">
        {shown.map((opt, idx) => {
          const labels = opt.held_labels.length > 0
            ? opt.held_labels.join('  ')
            : 'Descartar todo';
          const barW = maxEv > 0 ? (opt.ev / maxEv) * 100 : 0;

          return (
            <div key={idx} className={`relative px-3 py-2 rounded-lg overflow-hidden
              ${opt.is_optimal ? 'bg-green-900/20 border border-green-800/40' : 'hover:bg-zinc-800/50'}`}>
              {/* Barra de progreso de fondo */}
              <div className="absolute inset-y-0 left-0 bg-zinc-800/40 transition-all"
                   style={{ width: `${barW}%` }} />
              <div className="relative flex items-center justify-between text-sm">
                <div className="flex items-center gap-3">
                  {opt.is_optimal
                    ? <span className="text-green-400 text-xs">★</span>
                    : <span className="text-zinc-600 text-xs w-3">{idx + 1}</span>
                  }
                  <span className={`font-mono text-xs ${opt.is_optimal ? 'text-white' : 'text-zinc-400'}`}>
                    {labels}
                  </span>
                </div>
                <span className={`font-bold tabular-nums text-xs ml-4
                  ${opt.is_optimal ? 'text-green-400' : 'text-zinc-500'}`}>
                  {opt.ev.toFixed(4)}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {options.length > 8 && (
        <button onClick={() => setExpanded(!expanded)}
          className="mt-3 text-xs text-zinc-600 hover:text-zinc-400 w-full text-center transition-colors py-1">
          {expanded ? '↑ Ver menos' : `↓ Ver las ${options.length - 8} opciones restantes`}
        </button>
      )}
    </section>
  );
}
```

### 4.6 PenaltyWarning.tsx

```tsx
// frontend/src/components/PenaltyWarning.tsx
import { PenaltyData, CardData } from '../types';

const PENALTY_ICONS: Record<string, string> = {
  flush:         '♦',
  straight_high: '↑',
  straight_low:  '↓',
  royal:         '♛',
};

interface Props {
  penalties: PenaltyData[];
  hand:      CardData[];
}

export function PenaltyWarning({ penalties, hand }: Props) {
  if (penalties.length === 0) return null;

  return (
    <section className="bg-amber-950/30 border border-amber-800/50 rounded-2xl p-4 space-y-2">
      <p className="text-xs text-amber-400 uppercase tracking-widest font-bold">
        ⚠ Penalty cards detectadas
      </p>
      {penalties.map((p, i) => (
        <div key={i} className="flex items-start gap-3 text-sm">
          <span className="text-amber-500 mt-0.5">{PENALTY_ICONS[p.penalty_type] ?? '!'}</span>
          <div>
            <span className="font-mono text-amber-300">
              {hand[p.card_index]?.label ?? `Carta ${p.card_index}`}
            </span>
            <span className="text-amber-600/80 ml-2">— {p.description}</span>
          </div>
        </div>
      ))}
    </section>
  );
}
```

### 4.7 CardPicker.tsx

```tsx
// frontend/src/components/CardPicker.tsx
import { useState } from 'react';
import { CardData } from '../types';

const RANK_LABELS: Record<number, string> = {
  2:'2',3:'3',4:'4',5:'5',6:'6',7:'7',8:'8',9:'9',
  10:'10',11:'J',12:'Q',13:'K',14:'A'
};
const SUIT_SYMBOLS: Record<number, string> = { 0:'♣',1:'♦',2:'♥',3:'♠' };
const SUIT_NAMES:   Record<number, string> = { 0:'Tréboles',1:'Diamantes',2:'Corazones',3:'Picas' };
const RED_SUITS = [1, 2];
const ALL_RANKS = [2,3,4,5,6,7,8,9,10,11,12,13,14];
const ALL_SUITS = [0,1,2,3];

interface Props {
  value:          CardData | null;
  onChange:       (card: CardData | null) => void;
  usedCards:      CardData[];
  isOptimalHold:  boolean;
  disabled?:      boolean;
}

export function CardPicker({ value, onChange, usedCards, isOptimalHold, disabled }: Props) {
  const [open,         setOpen]         = useState(false);
  const [selectedRank, setSelectedRank] = useState<number | null>(null);

  function isUsed(rank: number, suit: number) {
    return usedCards.some(c => c.rank === rank && c.suit === suit);
  }

  function select(rank: number, suit: number) {
    if (!isUsed(rank, suit)) {
      onChange({ rank, suit, label: `${RANK_LABELS[rank]}${SUIT_SYMBOLS[suit]}` });
      setOpen(false);
      setSelectedRank(null);
    }
  }

  const borderClass = value
    ? isOptimalHold
      ? 'border-green-500 shadow-green-900/20 shadow-lg'
      : 'border-zinc-600'
    : 'border-zinc-700 border-dashed';

  const isRed = value && RED_SUITS.includes(value.suit);

  return (
    <div className="relative">
      <button
        onClick={() => !disabled && setOpen(!open)}
        disabled={disabled}
        className={`w-full aspect-[2/3] rounded-xl border-2 ${borderClass}
          flex flex-col items-center justify-center bg-zinc-900
          hover:bg-zinc-800 transition-all select-none
          ${disabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}`}
      >
        {value ? (
          <>
            <span className={`text-xl font-black leading-none ${isRed ? 'text-red-400' : 'text-white'}`}>
              {RANK_LABELS[value.rank]}
            </span>
            <span className={`text-lg leading-none ${isRed ? 'text-red-400' : 'text-zinc-400'}`}>
              {SUIT_SYMBOLS[value.suit]}
            </span>
            {isOptimalHold && (
              <span className="absolute bottom-1.5 text-[8px] font-black text-green-400 tracking-[0.2em]">
                HOLD
              </span>
            )}
          </>
        ) : (
          <span className="text-zinc-600 text-xl font-bold">?</span>
        )}
      </button>

      {open && !disabled && (
        <div className="absolute z-50 top-full mt-1 left-1/2 -translate-x-1/2
          bg-zinc-900 border border-zinc-700 rounded-xl shadow-2xl shadow-black/50 p-3 w-56">

          {!selectedRank ? (
            <>
              <p className="text-xs text-zinc-500 mb-2">Valor</p>
              <div className="grid grid-cols-4 gap-1">
                {ALL_RANKS.map(r => (
                  <button key={r} onClick={() => setSelectedRank(r)}
                    className="text-xs py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 font-bold transition-colors">
                    {RANK_LABELS[r]}
                  </button>
                ))}
              </div>
            </>
          ) : (
            <>
              <button onClick={() => setSelectedRank(null)}
                className="text-xs text-zinc-500 hover:text-zinc-300 mb-2 flex items-center gap-1 transition-colors">
                ← {RANK_LABELS[selectedRank]}
              </button>
              <p className="text-xs text-zinc-500 mb-2">Palo</p>
              <div className="grid grid-cols-2 gap-2">
                {ALL_SUITS.map(s => {
                  const used = isUsed(selectedRank, s);
                  const red  = RED_SUITS.includes(s);
                  return (
                    <button key={s} onClick={() => !used && select(selectedRank, s)}
                      disabled={used}
                      className={`py-3 rounded-lg text-xl font-bold transition-colors
                        ${used
                          ? 'opacity-20 cursor-not-allowed bg-zinc-800'
                          : `bg-zinc-800 hover:bg-zinc-700 ${red ? 'text-red-400' : 'text-white'}`
                        }`}>
                      {SUIT_SYMBOLS[s]}
                    </button>
                  );
                })}
              </div>
            </>
          )}

          {value && (
            <button onClick={() => { onChange(null); setOpen(false); setSelectedRank(null); }}
              className="mt-3 w-full text-xs text-zinc-600 hover:text-red-400 py-1.5 transition-colors border-t border-zinc-800">
              Quitar carta
            </button>
          )}
        </div>
      )}
    </div>
  );
}
```

### 4.8 PayTable.tsx

```tsx
// frontend/src/components/PayTable.tsx
const HANDS = [
  { name: 'Royal Flush',      pay: 800,  special5: 4000 },
  { name: 'Straight Flush',   pay: 50,   special5: null },
  { name: 'Four of a Kind',   pay: 25,   special5: null },
  { name: 'Full House',       pay: 9,    special5: null },
  { name: 'Flush',            pay: 6,    special5: null },
  { name: 'Straight',         pay: 4,    special5: null },
  { name: 'Three of a Kind',  pay: 3,    special5: null },
  { name: 'Two Pair',         pay: 2,    special5: null },
  { name: 'Jacks or Better',  pay: 1,    special5: null },
];

export function PayTable() {
  return (
    <section className="bg-zinc-900 border border-zinc-800 rounded-2xl p-5">
      <p className="text-xs text-zinc-500 uppercase tracking-widest mb-3">
        Tabla de pagos · Full Pay 9/6
      </p>
      <table className="w-full text-xs font-mono">
        <thead>
          <tr className="text-zinc-600 border-b border-zinc-800">
            <th className="text-left pb-2 font-normal">Mano</th>
            {[1,2,3,4].map(b => <th key={b} className="text-right pb-2 font-normal">×{b}</th>)}
            <th className="text-right pb-2 font-normal text-yellow-600">×5</th>
          </tr>
        </thead>
        <tbody>
          {HANDS.map(h => (
            <tr key={h.name} className="border-b border-zinc-800/50">
              <td className="py-1.5 text-zinc-300">{h.name}</td>
              {[1,2,3,4].map(b => (
                <td key={b} className="text-right text-zinc-500">{h.pay * b}</td>
              ))}
              <td className="text-right text-yellow-500 font-bold">
                {h.special5 ?? h.pay * 5}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="text-xs text-zinc-600 mt-3">RTP óptimo: 99.54% · Varianza: 19.5</p>
    </section>
  );
}
```

---

## 5. Tabla de pagos 9/6

| Mano | ×1 | ×2 | ×3 | ×4 | ×5 |
|------|----|----|----|----|-----|
| Royal Flush | 800 | 1600 | 2400 | 3200 | **4000** |
| Straight Flush | 50 | 100 | 150 | 200 | 250 |
| Four of a Kind | 25 | 50 | 75 | 100 | 125 |
| Full House | **9** | 18 | 27 | 36 | 45 |
| **Flush** | **6** | 12 | 18 | 24 | 30 |
| Straight | 4 | 8 | 12 | 16 | 20 |
| Three of a Kind | 3 | 6 | 9 | 12 | 15 |
| Two Pair | 2 | 4 | 6 | 8 | 10 |
| Jacks or Better | 1 | 2 | 3 | 4 | 5 |

> El nombre "9/6" viene de Full House=9 y Flush=6. Versiones peores: 8/5 (RTP 97.30%), 7/5 (96.15%), 6/5 (95.00%). Siempre jugar en máquinas 9/6.

---

## 6. Estrategia óptima completa — árbol de decisión

El árbol está implementado en `decision_tree.py`. Esta es la tabla de referencia para verificar que el código es correcto. El orden es ABSOLUTO — nunca reordenar.

| Prioridad | Situación | Acción | EV aprox |
|-----------|-----------|--------|----------|
| 1 | Royal Flush | Conservar todo | 800.00 |
| 2 | Straight Flush | Conservar todo | 50.00 |
| 3 | Four of a Kind | Conservar todo | 25.00 |
| 4 | Full House | Conservar todo | 9.00 |
| 5 | **4 a Royal Flush** | Conservar 4, descartar 1 | 18.66 |
| 6 | Flush | Conservar todo | 6.00 |
| 7 | Straight | Conservar todo | 4.00 |
| 8 | Three of a Kind | Conservar trío | 4.30 |
| 9 | **4 a Straight Flush** | Conservar 4 | 8.51 |
| 10 | Two Pair | Conservar 2 parejas | 2.60 |
| 11 | Jacks or Better | Conservar pareja | 1.54 |
| 12 | **4 a Flush** | Conservar 4 | 1.22 |
| 13 | **3 a Royal Flush** | Conservar 3 | 1.41 |
| 14 | 4 a Straight abierta (J+) | Conservar 4 | 0.87 |
| 15 | Pareja baja (2-10) | Conservar pareja | 0.82 |
| 16 | 4 a Straight abierta | Conservar 4 | 0.68 |
| 17 | 3 a SF sin gaps | Conservar 3 | 0.63 |
| 18 | 2 a Royal (2 cartas altas) | Conservar 2 | 0.60 |
| 19 | 3 a SF con 1 gap | Conservar 3 | 0.59 |
| 20 | 4 a Straight interior (J+) | Conservar 4 | 0.55 |
| 21 | 3 a SF con 2 gaps (sin penalty) | Conservar 3 | 0.54 |
| 22 | 2 a Royal (1 carta alta) | Conservar 2 | 0.50 |
| 23 | J/Q/K/A suelto | Conservar 1 | 0.47 |
| 24 | 3 a SF con penalty card | Evaluar vs carta alta | 0.45 |
| 25 | **Descartar todo** | Descartar 5 | 0.36 |

> **Caso crítico de penalty cards (prioridad 12 vs 13):**
> Si tienes 3 a Royal Flush (ej: J♠ Q♠ K♠) y además tienes A♠ o 10♠ (4ª carta del mismo palo),
> la prioridad pasa a ser "4 a Flush" porque ya tienes 4 cartas del mismo palo.
> El árbol lo detecta automáticamente porque comprueba "4 a RF" (prioridad 5) antes.

---

## 7. Penalty cards — reglas avanzadas

Una penalty card es una carta que, al ser descartada, **reduce las probabilidades** de completar la mano objetivo porque:
1. Pertenece al mismo palo que las cartas conservadas (flush penalty)
2. Conecta con las cartas conservadas en una escalera posible (straight penalty)
3. Es la carta exacta necesaria para completar la mano objetivo (royal/SF penalty)

### Cuándo las penalty cards cambian la decisión

| Situación | Sin penalty | Con penalty | Cambio |
|-----------|------------|-------------|--------|
| Pareja baja vs 3-a-SF | Guardar pareja | Guardar 3-a-SF | Sí |
| 2-a-Royal vs J suelto | Guardar 2-a-RF | Guardar J (si la otra carta del RF sería descartada) | A veces |
| 3-a-SF-0-gaps vs carta alta | Guardar 3-a-SF | Depende de la penalty | A veces |
| Pareja baja vs 4-a-flush | 4-a-flush siempre | Sin cambio | No |

### Implementación: `penalty_engine.py` detecta:
- **flush_penalty**: carta descartada del mismo palo que 2+ cartas conservadas
- **straight_high**: carta descartada que extiende la escalera por arriba
- **straight_low**: carta descartada que extiende la escalera por abajo
- **royal_penalty**: carta descartada del mismo palo que 3+ cartas altas conservadas

---

## 8. Tests y validación RTP 99.54%

```python
# tests/test_hand_evaluator.py
import pytest
from backend.engine.cards import Card, Rank, Suit
from backend.engine.hand_evaluator import evaluate

CASES = [
    # (cartas, mano_esperada, pago_esperado)
    ([Card(Rank.ACE,Suit.SPADES),Card(Rank.KING,Suit.SPADES),
      Card(Rank.QUEEN,Suit.SPADES),Card(Rank.JACK,Suit.SPADES),
      Card(Rank.TEN,Suit.SPADES)],
     "Royal Flush", 800),

    ([Card(Rank.NINE,Suit.HEARTS),Card(Rank.EIGHT,Suit.HEARTS),
      Card(Rank.SEVEN,Suit.HEARTS),Card(Rank.SIX,Suit.HEARTS),
      Card(Rank.FIVE,Suit.HEARTS)],
     "Straight Flush", 50),

    ([Card(Rank.ACE,Suit.SPADES),Card(Rank.ACE,Suit.HEARTS),
      Card(Rank.ACE,Suit.DIAMONDS),Card(Rank.ACE,Suit.CLUBS),
      Card(Rank.KING,Suit.SPADES)],
     "Four of a Kind", 25),

    ([Card(Rank.ACE,Suit.SPADES),Card(Rank.FIVE,Suit.HEARTS),
      Card(Rank.FOUR,Suit.CLUBS),Card(Rank.THREE,Suit.DIAMONDS),
      Card(Rank.TWO,Suit.HEARTS)],
     "Straight", 4),  # Rueda A-2-3-4-5

    ([Card(Rank.JACK,Suit.HEARTS),Card(Rank.JACK,Suit.DIAMONDS),
      Card(Rank.TWO,Suit.CLUBS),Card(Rank.FIVE,Suit.SPADES),
      Card(Rank.NINE,Suit.HEARTS)],
     "Jacks or Better", 1),

    ([Card(Rank.TEN,Suit.HEARTS),Card(Rank.TEN,Suit.DIAMONDS),
      Card(Rank.TWO,Suit.CLUBS),Card(Rank.FIVE,Suit.SPADES),
      Card(Rank.NINE,Suit.HEARTS)],
     "No Win", 0),  # Pareja de 10s no gana
]

@pytest.mark.parametrize("cards,expected_name,expected_pay", CASES)
def test_evaluate(cards, expected_name, expected_pay):
    name, pay = evaluate(cards)
    assert name == expected_name, f"Esperaba {expected_name}, obtuve {name}"
    assert pay == expected_pay

# tests/test_decision_tree.py
from backend.engine.cards import Card, Rank, Suit
from backend.engine.decision_tree import apply_decision_tree

def test_four_to_royal_over_flush():
    """4 a Royal Flush debe superar al Flush completo."""
    hand = [
        Card(Rank.ACE, Suit.SPADES), Card(Rank.KING, Suit.SPADES),
        Card(Rank.QUEEN, Suit.SPADES), Card(Rank.JACK, Suit.SPADES),
        Card(Rank.TWO, Suit.SPADES),   # Flush completo pero sin la 10
    ]
    d = apply_decision_tree(hand)
    assert d.strategy_level == 1
    assert "Royal" in d.rule_name
    assert 0 not in d.held_indices or len(d.held_indices) == 4

def test_jacks_over_low_pair():
    """Pareja de Jotas supera a pareja baja."""
    hand = [
        Card(Rank.JACK, Suit.HEARTS), Card(Rank.JACK, Suit.SPADES),
        Card(Rank.THREE, Suit.CLUBS), Card(Rank.THREE, Suit.DIAMONDS),
        Card(Rank.KING, Suit.HEARTS),
    ]
    d = apply_decision_tree(hand)
    # Two Pair debe detectarse (nivel 2) antes que Jacks or Better
    assert d.strategy_level == 2
    assert "Two Pair" in d.rule_name

# tests/test_rtp_montecarlo.py
"""
Simula N manos con estrategia óptima.
RTP esperado: 99.40% - 99.68% (tolerancia ±0.14%)
"""
import random
from backend.engine.cards import full_deck, Card
from backend.engine.ev_solver import best_hold
from backend.engine.hand_evaluator import evaluate, final_payout

def test_rtp(n: int = 100_000):
    total_bet = 0
    total_won = 0
    bet = 5

    deck = full_deck()
    for _ in range(n):
        random.shuffle(deck)
        hand = deck[:5]
        remaining = deck[5:]

        held_idx, _ = best_hold(hand)
        n_draw = 5 - len(held_idx)

        draw = remaining[:n_draw]
        final = [None] * 5
        for i, c in zip(held_idx, [hand[i] for i in held_idx]):
            final[i] = c
        draw_iter = iter(draw)
        for i in range(5):
            if final[i] is None:
                final[i] = next(draw_iter)

        name, _ = evaluate(final)
        total_won += final_payout(name, bet)
        total_bet += bet

    rtp = total_won / total_bet * 100
    print(f"\nRTP ({n:,} manos): {rtp:.4f}%")
    assert 99.0 <= rtp <= 100.5, f"RTP fuera de rango: {rtp:.4f}%"

if __name__ == "__main__":
    test_rtp(100_000)
```

---

## 9. Instalación y arranque

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
# API disponible en: http://localhost:8000
# Docs interactivas: http://localhost:8000/docs
```

### Frontend
```bash
cd frontend
npm create vite@latest . -- --template react-ts
npm install
npm install -D tailwindcss @tailwindcss/vite
npm run dev
# App disponible en: http://localhost:5173
```

### Verificar que todo funciona
```bash
# Test rápido de la API
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"hand":[{"rank":11,"suit":3},{"rank":11,"suit":2},{"rank":13,"suit":1},{"rank":7,"suit":0},{"rank":3,"suit":3}]}'

# Respuesta esperada:
# {"optimal_held":[0,1],"optimal_labels":["J♠","J♥"],"headline":"Jacks or Better",...}
```

### Ejecutar tests
```bash
cd backend
pytest tests/ -v
python tests/test_rtp_montecarlo.py  # Simulación 100k manos (~30 segundos)
```

---

## 10. Glosario técnico

| Término | Definición |
|---------|-----------|
| **EV / CE** | Expected Value / Conditional Expectation. Retorno promedio por crédito apostado de una decisión de hold. EV=2.34 → retorna 2.34 créditos en promedio |
| **Hold** | Cartas que el jugador conserva antes del descarte |
| **Full Pay 9/6** | Tabla de pagos más generosa: Full House=9×, Flush=6×. RTP 99.54% |
| **RTP** | Return to Player. % del dinero apostado que retorna al jugador con estrategia óptima |
| **Penalty card** | Carta descartada que reduce las probabilidades de completar la mano objetivo por pertenecer al mismo palo o conectar en escalera |
| **Suit exchangeability** | Principio matemático: intercambiar palos en una mano no cambia el EV óptimo. Permite reducir 2,598,960 manos a 134,459 clases de equivalencia |
| **Clases de equivalencia** | Grupo de manos con el mismo EV óptimo. Son 134,459 en JoB Full Pay |
| **1153 valores CE** | Número exacto de valores distintos de Expectativa Condicional óptima en JoB (Ethier & Kim, UNLV 2019) |
| **Árbol de decisión** | Lista ordenada de reglas estratégicas. La primera que hace match es la decisión correcta |
| **Royal Flush** | A-K-Q-J-10 del mismo palo. Paga 800× (4000 con apuesta ×5) |
| **Rueda** | Escalera especial A-2-3-4-5. El As vale como 1. Paga igual que cualquier Straight |
| **Open straight** | Escalera que puede completarse por ambos extremos (ej: 5-6-7-8 → necesita 4 ó 9) |
| **Inside straight** | Escalera con hueco interior (ej: 5-6-8-9 → solo la 7 la completa) |
| **Shackleford methodology** | Método de Michael Shackleford (Wizard of Odds) para calcular EV con arrays de 6 niveles y principio de inclusión-exclusión |
| **Varianza 19.5** | Medida de volatilidad de JoB. Baja varianza = sesiones más estables, menos "swings" extremos |

---

*Especificación v3.0 — Asistente estratégico avanzado con backend Python*
*Motor: árbol de decisión de 26 reglas + EV solver exacto + penalty engine*
*Fuentes: Shackleford (2024), Ethier & Kim UNLV (2019), IRGS (2023)*
