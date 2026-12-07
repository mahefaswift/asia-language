"""
services/srs.py
Implémentation de l'algorithme SM-2 (Spaced Repetition System).
Calcule le prochain intervalle de révision selon la qualité de la réponse.
"""

from datetime import datetime, timedelta, timezone
from dataclasses import dataclass

@dataclass
class SRSResult:
    srs_level:    int
    ease_factor:  float
    interval_days: int
    next_review_at: datetime


def sm2_update(
    quality: int,          # 0=blackout, 1=difficile, 2=correct, 3=facile
    srs_level: int,        # niveau SRS actuel (0-8)
    ease_factor: float,    # facteur de facilité actuel (≥ 1.3)
    interval_days: int,    # intervalle actuel en jours
) -> SRSResult:
    """
    Algorithme SM-2 adapté.
    quality : 0 = oublié total, 1 = difficile, 2 = correct, 3 = facile

    Règles :
    - Si quality < 2 → réinitialisation (srs_level = 0, interval = 1)
    - Si quality >= 2 → avance dans les niveaux + ajuste l'intervalle
    """
    # Ajustement du facteur de facilité
    new_ef = ease_factor + (0.1 - (3 - quality) * (0.08 + (3 - quality) * 0.02))
    new_ef = max(1.3, min(2.5, new_ef))  # clamp entre 1.3 et 2.5

    if quality < 2:
        # Réponse incorrecte → retour au début
        new_level    = 0
        new_interval = 1
    else:
        # Réponse correcte → progression
        new_level = min(srs_level + 1, 8)

        if srs_level == 0:
            new_interval = 1
        elif srs_level == 1:
            new_interval = 3
        else:
            new_interval = round(interval_days * new_ef)
            new_interval = max(new_interval, interval_days + 1)

        # Bonus si très facile
        if quality == 3:
            new_interval = round(new_interval * 1.3)

    next_review = datetime.now(timezone.utc) + timedelta(days=new_interval)

    return SRSResult(
        srs_level=new_level,
        ease_factor=round(new_ef, 2),
        interval_days=new_interval,
        next_review_at=next_review,
    )
