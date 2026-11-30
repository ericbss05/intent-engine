"""Limiteur de débit à fenêtre glissante, EN MÉMOIRE, par clé (identifiant utilisateur).

Limite connue : le compteur est propre à chaque processus. Avec plusieurs instances de l'API la
limite réelle est multipliée par leur nombre : il faudra un compteur partagé (base de données ou
cache) AVANT d'activer l'aperçu en production (voir ADR 0017, « condition d'activation »).
"""

import threading
import time
from collections import deque


class RateLimiter:
    def __init__(self, max_calls: int, window_s: float = 60.0) -> None:
        self._max = max_calls
        self._window = window_s
        self._calls: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            calls = self._calls.setdefault(key, deque())
            while calls and now - calls[0] > self._window:
                calls.popleft()
            if len(calls) >= self._max:
                return False
            calls.append(now)
            # Ménage : on oublie les clés inactives pour ne pas grossir sans fin.
            if len(self._calls) > 10_000:
                self._calls = {
                    k: v for k, v in self._calls.items() if v and now - v[-1] <= self._window
                }
            return True
