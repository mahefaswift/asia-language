"""tests/test_db_connection.py
Test de connexion à la base de données MySQL.
Lancez avec : pytest tests/test_db_connection.py -v
"""

import pytest
from sqlalchemy import text
from app.db.database import engine, SessionLocal
from app.models.character import Language, Character, CharacterCategory


def test_engine_connects():
    """Vérifie que SQLAlchemy peut se connecter à MySQL."""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1"))
        assert result.fetchone()[0] == 1, "La connexion MySQL a échoué."


def test_charset_is_utf8mb4():
    """Vérifie que l'encodage utf8mb4 est bien configuré."""
    with engine.connect() as conn:
        result = conn.execute(text("SELECT @@character_set_connection"))
        charset = result.fetchone()[0]
        assert charset == "utf8mb4", f"Charset attendu: utf8mb4, reçu: {charset}"


def test_languages_seeded():
    """Vérifie que les langues ont bien été insérées par le script seed."""
    db = SessionLocal()
    try:
        langs = db.query(Language).all()
        codes = [l.code for l in langs]
        assert "ja" in codes, "Japonais manquant"
        assert "ko" in codes, "Coréen manquant"
        assert "zh" in codes, "Mandarin manquant"
        assert len(langs) >= 3
    finally:
        db.close()


def test_characters_exist():
    """Vérifie qu'au moins 10 caractères ont été insérés."""
    db = SessionLocal()
    try:
        count = db.query(Character).count()
        assert count >= 10, f"Seulement {count} caractère(s) en base."
    finally:
        db.close()


def test_katakana_vowel_a():
    """Vérifie que le katakana ア est correctement inséré avec son romaji."""
    db = SessionLocal()
    try:
        char = db.query(Character).filter(Character.symbol == "ア").first()
        assert char is not None, "Le katakana ア est manquant."
        assert char.romaji == "a", f"Romaji attendu 'a', reçu '{char.romaji}'"
        assert char.stroke_count == 2
    finally:
        db.close()


def test_mandarin_ni_hao():
    """Vérifie que le caractère 你 est correctement en base avec son pinyin."""
    db = SessionLocal()
    try:
        char = db.query(Character).filter(Character.symbol == "你").first()
        assert char is not None, "Le caractère mandarin 你 est manquant."
        assert char.pinyin == "nǐ"
        assert char.tone == 3
    finally:
        db.close()


def test_hangul_annyeong():
    """Vérifie que 안녕 est en base avec sa romanisation."""
    db = SessionLocal()
    try:
        char = db.query(Character).filter(Character.symbol == "안녕").first()
        assert char is not None, "La syllabe coréenne 안녕 est manquante."
        assert "annyeong" in char.romanization.lower()
    finally:
        db.close()
