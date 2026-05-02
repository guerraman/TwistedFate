import sys
import os

# Añadir el directorio padre al path para poder importar módulos de backend
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.cards import full_deck
from engine.ev_solver import solve

def run_precompute():
    """
    Simula la carga inicial de tablas de equivalencia para reducir la latencia
    del primer request en la API de FastAPI.
    """
    print("Iniciando precomputación de estrategias...")
    deck = full_deck()
    
    # Resolver algunas manos básicas para popular el cache LRU (_ev_cache)
    sample_hands = [
        deck[0:5],      # Royal Flush
        deck[13:18],    # Escaleras
        deck[26:31],    # Otra combinación
    ]
    
    for hand in sample_hands:
        solve(hand)
        
    print("Precomputación inicial finalizada. Caché preparado.")

if __name__ == "__main__":
    run_precompute()
