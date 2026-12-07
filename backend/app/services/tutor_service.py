"""
services/tutor_service.py
Service pour le Tuteur IA Conversationnel spécialisé dans l'apprentissage des langues asiatiques.
Supporte les API Gemini / OpenAI lorsqu'une clé est configurée, avec un moteur pédagogique
expert local intégré garantissant un fonctionnement 100% autonome et immédiat.
"""

import logging
import re
from typing import Dict, List, Optional
import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.character import Character, Language
from app.schemas.tutor import ChatMessage, TutorChatRequest, TutorChatResponse

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Tu es Sensei/Laoshi/Seonsaengnim, le tuteur IA conversationnel d'AsiaLang.
Tu es expert en linguistique asiatique (Mandarin, Coréen, Japonais).
Ton rôle :
- Aider l'élève avec pédagogie, bienveillance et clarté.
- Toujours donner la translitération (Pinyin avec tons, Romaji, ou Romanisation Révisée) ET la traduction en français.
- Décomposer les caractères complexes en radicaux, ordre des traits et moyens mnémotechniques.
- Fournir des exemples concrets du quotidien.
- Rester concis, structuré (puces, gras) et interactif (encouragements).
"""


async def get_tutor_response(request: TutorChatRequest, db: Session) -> TutorChatResponse:
    """
    Orchestre la réponse du tuteur IA :
    1. Essaie Gemini si GEMINI_API_KEY est présent.
    2. Sinon essaie OpenAI si OPENAI_API_KEY est présent.
    3. Sinon utilise le moteur pédagogique local expert AsiaLang.
    """
    target_lang = _resolve_target_language(request, db)

    # 1. Google Gemini API
    if settings.GEMINI_API_KEY:
        try:
            return await _call_gemini_api(request, target_lang)
        except Exception as exc:
            logger.warning(f"Échec de l'appel Gemini, bascule sur le tuteur local : {exc}")

    # 2. OpenAI API
    if settings.OPENAI_API_KEY:
        try:
            return await _call_openai_api(request, target_lang)
        except Exception as exc:
            logger.warning(f"Échec de l'appel OpenAI, bascule sur le tuteur local : {exc}")

    # 3. Moteur Pédagogique Local Expert (autonome)
    return _generate_local_expert_response(request, target_lang, db)


def _resolve_target_language(request: TutorChatRequest, db: Session) -> str:
    """Déduit la langue cible de la conversation."""
    if request.language in ("ja", "ko", "zh"):
        return request.language

    # Si un symbole de caractère est passé, chercher sa langue dans la base
    if request.character_symbol:
        char = db.query(Character).filter(Character.symbol == request.character_symbol).first()
        if char and char.language:
            return char.language.code

    # Détection rudimentaire dans le message
    msg = request.message.lower()
    if any(k in msg for k in ["japonais", "kanji", "katakana", "hiragana", "romaji", "jlpt", "arigato", "konnichiwa"]):
        return "ja"
    if any(k in msg for k in ["coréen", "hangeul", "hangul", "korean", "topik", "annyeong", "oppa"]):
        return "ko"
    if any(k in msg for k in ["chinois", "mandarin", "hanzi", "pinyin", "hsk", "nihao"]):
        return "zh"

    return "ja"  # Défaut


async def _call_gemini_api(request: TutorChatRequest, target_lang: str) -> TutorChatResponse:
    """Appel à l'API Google Gemini via REST."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={settings.GEMINI_API_KEY}"

    contents = []
    # Contexte initial
    context_note = f"Langue étudiée : {target_lang}."
    if request.character_symbol:
        context_note += f" L'élève regarde actuellement le caractère '{request.character_symbol}'."

    contents.append({
        "role": "user",
        "parts": [{"text": f"{SYSTEM_PROMPT}\n{context_note}\n\nQuestion de l'élève : {request.message}"}]
    })

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(url, json={"contents": contents})
        resp.raise_for_status()
        data = resp.json()

    candidates = data.get("candidates", [])
    if not candidates:
        raise ValueError("Aucune réponse retournée par Gemini")

    reply_text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
    pronunciation = _extract_pronunciation_candidate(reply_text, request.character_symbol)
    suggestions = _build_default_suggestions(target_lang, request.character_symbol)

    return TutorChatResponse(
        reply=reply_text,
        language=target_lang,
        pronunciation_text=pronunciation,
        suggested_questions=suggestions,
        provider="gemini",
    )


async def _call_openai_api(request: TutorChatRequest, target_lang: str) -> TutorChatResponse:
    """Appel à l'API OpenAI via REST."""
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if request.character_symbol:
        messages.append({
            "role": "system",
            "content": f"Contexte : L'élève étudie actuellement le caractère '{request.character_symbol}' ({target_lang})."
        })

    for h in (request.history or [])[-4:]:
        messages.append({"role": h.role, "content": h.content})

    messages.append({"role": "user", "content": request.message})

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            url,
            headers=headers,
            json={"model": "gpt-4o-mini", "messages": messages, "temperature": 0.7},
        )
        resp.raise_for_status()
        data = resp.json()

    reply_text = data["choices"][0]["message"]["content"]
    pronunciation = _extract_pronunciation_candidate(reply_text, request.character_symbol)
    suggestions = _build_default_suggestions(target_lang, request.character_symbol)

    return TutorChatResponse(
        reply=reply_text,
        language=target_lang,
        pronunciation_text=pronunciation,
        suggested_questions=suggestions,
        provider="openai",
    )


def _generate_local_expert_response(
    request: TutorChatRequest, target_lang: str, db: Session
) -> TutorChatResponse:
    """
    Générateur expert local sans clé externe :
    Interroge la base MySQL pour contextualiser la réponse, expliquer les traits,
    les translitérations, les nuances grammaticales et donner des exemples.
    """
    query = request.message.lower().strip()
    char_symbol = request.character_symbol

    # Si le message mentionne explicitement un caractère de la base ou si un caractère est actif
    char = None
    if char_symbol:
        char = db.query(Character).filter(Character.symbol == char_symbol).first()
    else:
        # Recherche si un symbole connu est présent dans la question
        potential_chars = db.query(Character).all()
        for c in potential_chars:
            if c.symbol in request.message:
                char = c
                target_lang = c.language.code if c.language else target_lang
                break

    # 1. Demande d'explication d'un caractère
    if char and any(k in query for k in ["explique", "c'est quoi", "signifie", "sens", "détail", "raconte", "qui est-ce"]):
        reply = _format_character_explanation(char)
        pronounce = char.symbol
        suggestions = [
            f"Comment écrire '{char.symbol}' ?",
            f"Donne-moi une phrase d'exemple avec '{char.symbol}'",
            f"Fais-moi un quiz rapide sur ce niveau"
        ]

    # 2. Ordre des traits / Écriture
    elif char and any(k in query for k in ["trait", "écrire", "ordre", "dessiner", "stroke"]):
        reply = _format_stroke_explanation(char)
        pronounce = char.symbol
        suggestions = [
            f"Quelle est la prononciation exacte de '{char.symbol}' ?",
            "Quel est le radical ?",
            "Passe au caractère suivant"
        ]

    # 3. Prononciation / Phonétique / Tons
    elif any(k in query for k in ["pronon", "ton", "accent", "pinyin", "romaji", "lire", "dire"]):
        reply = _format_pronunciation_guide(target_lang, char)
        pronounce = char.symbol if char else ("你好" if target_lang == "zh" else "ありがとう")
        suggestions = [
            "Fais-moi écouter ce son",
            "Quelle est la différence avec le français ?",
            "Donne-moi un mot facile à mémoriser"
        ]

    # 4. Exemples de phrases / Dialogue
    elif any(k in query for k in ["phrase", "exemple", "dialogue", "situation", "contexte"]):
        reply = _format_example_sentences(target_lang, char, db)
        pronounce = char.symbol if char else "안녕하세요"
        suggestions = [
            "Comment répondre poliment à cela ?",
            "Quelle est la version familière ?",
            "Fais-moi un test de compréhension"
        ]

    # 5. Quiz / Exercice interactif
    elif any(k in query for k in ["quiz", "test", "exercice", "entraîne", "question"]):
        reply, suggestions = _generate_interactive_quiz(target_lang, db)
        pronounce = None

    # 6. Salutations et généralités
    elif any(k in query for k in ["bonjour", "salut", "hello", "coucou", "konnichiwa", "nihao", "annyeong"]):
        reply = _format_greeting_response(target_lang)
        pronounce = "こんにちは" if target_lang == "ja" else ("안녕하세요" if target_lang == "ko" else "你好")
        suggestions = [
            "Apprends-moi à me présenter",
            "Quels sont les caractères les plus utiles pour débuter ?",
            "Comment fonctionne le système d'écriture ?"
        ]

    # 7. Réponse générale pédagogique
    else:
        reply = _format_general_pedagogical_answer(request.message, target_lang, char)
        pronounce = char.symbol if char else None
        suggestions = _build_default_suggestions(target_lang, char.symbol if char else None)

    return TutorChatResponse(
        reply=reply,
        language=target_lang,
        pronunciation_text=pronounce,
        suggested_questions=suggestions,
        provider="local_expert",
    )


def _format_character_explanation(char: Character) -> str:
    """Rédige une fiche explicative complète pour un caractère."""
    meaning = char.meaning_fr or char.meaning_en or "Non défini"
    lines = [
        f"### 🎯 Focus sur le caractère **{char.symbol}**",
        "",
        f"- **Signification principale** : {meaning}",
    ]

    if char.romaji:
        lines.append(f"- **Romaji (lecture)** : `{char.romaji}`")
    if char.pinyin:
        tone_txt = f" (Ton {char.tone})" if char.tone else ""
        lines.append(f"- **Pinyin** : `{char.pinyin}`{tone_txt} *(numérique : {char.pinyin_numeric})*")
    if char.romanization and not char.pinyin and not char.romaji:
        lines.append(f"- **Romanisation** : `{char.romanization}`")
    if char.ipa:
        lines.append(f"- **Alphabet Phonétique (IPA)** : `{char.ipa}`")
    if char.stroke_count:
        lines.append(f"- **Nombre de traits** : **{char.stroke_count}** traits")
    if char.radical:
        lines.append(f"- **Radical clé** : `{char.radical}` (composante essentielle du sens)")

    lines.append("")
    # Mnémotechnique si existante
    if char.mnemonics:
        lines.append(f"💡 **Astuce mnémotechnique** : *{char.mnemonics[0].content}*")
        lines.append("")

    lines.append("👉 Tu peux cliquer sur l'icône 🔊 pour écouter la prononciation native !")
    return "\n".join(lines)


def _format_stroke_explanation(char: Character) -> str:
    """Détaille l'ordre des traits et la calligraphie."""
    lines = [
        f"### ✏️ Ordre des traits pour **{char.symbol}**",
        "",
        f"Ce caractère s'écrit en **{char.stroke_count or 'quelques'} traits** précis.",
    ]

    if char.stroke_order_data and isinstance(char.stroke_order_data, dict):
        desc = char.stroke_order_data.get("description")
        if desc:
            lines.append(f"**Règle d'enchaînement** : {desc}")

    lines.extend([
        "",
        "**Règles d'or de la calligraphie asiatique :**",
        "1. De haut en bas (du sommet vers la base)",
        "2. De gauche à droite",
        "3. Les traits horizontaux avant les traits verticaux qui les croisent",
        "4. Fermer la boîte en dernier si le caractère a un enclos extérieur",
    ])
    return "\n".join(lines)


def _format_pronunciation_guide(target_lang: str, char: Optional[Character]) -> str:
    """Fournit un guide de prononciation détaillé."""
    if target_lang == "zh":
        return (
            "### 🇨🇳 Les 4 Tons du Mandarin\n\n"
            "Le chinois mandarin est une langue à tons. La même syllabe change de sens selon l'intonation :\n"
            "- **1er ton (plat / haut)** : `mā` (voix haute et stable, comme chez le médecin : *aaaah*)\n"
            "- **2e ton (montant)** : `má` (comme une question de surprise : *hein ?*)\n"
            "- **3e ton (descendant-remontant)** : `mǎ` (voix grave qui descend puis remonte légèrement)\n"
            "- **4e ton (sec / descendant)** : `mà` (ordre bref et ferme : *non !*)\n"
            "- **Ton neutre** : `ma` (léger et court)"
            + (f"\n\nPour **{char.symbol}** (`{char.pinyin}`), on utilise le **ton {char.tone}** !" if char and char.tone else "")
        )
    elif target_lang == "ko":
        return (
            "### 🇰🇷 Prononciation du Hangeul (한글)\n\n"
            "L'alphabet coréen est l'un des plus scientifiques au monde :\n"
            "- Chaque bloc syllabique assemble **Consonne Initiale + Voyelle (+ Consonne Finale/Batchim)**.\n"
            "- **Exemple** : `ㄱ` (g/k) + `ㅏ` (a) = `가` (ga).\n"
            "- La consonne `ㅇ` est **muette** lorsqu'elle commence une syllabe (comme dans `아` = 'a'), "
            "mais se prononce **[ng]** lorsqu'elle termine un bloc (comme dans `강` = 'gang')."
        )
    else:
        return (
            "### 🇯🇵 Guide de prononciation Japonaise\n\n"
            "- Les voyelles sont pures et courtes : **A, I, U, E, O** (le 'u' se prononce entre 'ou' et 'eu').\n"
            "- Les syllabaires : **Hiragana** (pour la grammaire et mots japonais natifs) et **Katakana** (pour les mots d'origine étrangère comme *Kōhī* = café).\n"
            "- Attention à l'allongement vocalique et aux doubles consonnes (*chīsai* vs *chisai*)."
        )


def _format_example_sentences(target_lang: str, char: Optional[Character], db: Session) -> str:
    """Génère des phrases d'exemples pratiques."""
    if char and char.examples:
        lines = [f"### 📖 Exemples d'usage avec **{char.symbol}** :\n"]
        for ex in char.examples:
            lines.append(f"- **{ex.original}**")
            if ex.romanization:
                lines.append(f"  *Prononciation :* `{ex.romanization}`")
            if ex.translation_fr:
                lines.append(f"  *Traduction :* {ex.translation_fr}")
            lines.append("")
        return "\n".join(lines)

    # Exemples génériques si pas d'exemples spécifiques
    if target_lang == "zh":
        return (
            "### 🇨🇳 Phrases indispensables en Mandarin :\n\n"
            "- **你好！** (`Nǐ hǎo!`) — *Bonjour !*\n"
            "- **谢谢！** (`Xièxie!`) — *Merci !*\n"
            "- **我是法国人。** (`Wǒ shì Fǎguó rén.`) — *Je suis français(e).*\n"
            "- **再见！** (`Zàijiàn!`) — *Au revoir !*"
        )
    elif target_lang == "ko":
        return (
            "### 🇰🇷 Phrases indispensables en Coréen :\n\n"
            "- **안녕하세요!** (`Annyeonghaseyo!`) — *Bonjour ! (poli)*\n"
            "- **감사합니다!** (`Gamsahamnida!`) — *Merci beaucoup !*\n"
            "- **반가워요.** (`Bangawoyo.`) — *Enchanté(e).*\n"
            "- **잘 가요.** (`Jal gayo.`) — *Bon retour / Au revoir.*"
        )
    else:
        return (
            "### 🇯🇵 Phrases indispensables en Japonais :\n\n"
            "- **こんにちは！** (`Konnichiwa!`) — *Bonjour !*\n"
            "- **ありがとう ございます！** (`Arigatō gozaimasu!`) — *Merci beaucoup !*\n"
            "- **はじめまして。** (`Hajimemashite.`) — *Enchanté de faire votre connaissance.*\n"
            "- **すみません。** (`Sumimasen.`) — *Excusez-moi / Pardon.*"
        )


def _generate_interactive_quiz(target_lang: str, db: Session) -> tuple[str, List[str]]:
    """Génère un mini-quiz adapté pour tester les réflexes de l'élève."""
    if target_lang == "zh":
        quiz_text = (
            "### 🧠 Mini-Quiz Mandarin : Les Salutations !\n\n"
            "Que signifie l'expression **你好 (nǐ hǎo)** ?\n\n"
            "**A)** Merci\n"
            "**B)** Bonjour\n"
            "**C)** Au revoir\n\n"
            "Tape ta réponse (A, B ou C) ci-dessous !"
        )
        suggestions = ["Réponse B : Bonjour !", "Réponse A : Merci", "Explique les deux caractères"]
    elif target_lang == "ko":
        quiz_text = (
            "### 🧠 Mini-Quiz Hangeul !\n\n"
            "Quelle voyelle correspond au symbole **ㅏ** ?\n\n"
            "**A)** Le son [o]\n"
            "**B)** Le son [i]\n"
            "**C)** Le son [a]\n\n"
            "Choisis ton option !"
        )
        suggestions = ["Réponse C : [a]", "Réponse B : [i]", "Comment s'écrit [o] ?"]
    else:
        quiz_text = (
            "### 🧠 Mini-Quiz Katakana !\n\n"
            "À quelle voyelle correspond le caractère Katakana **ア** ?\n\n"
            "**A)** [a]\n"
            "**B)** [u]\n"
            "**C)** [e]\n\n"
            "À toi de jouer !"
        )
        suggestions = ["Réponse A : Voyelle [a]", "Réponse B : Voyelle [u]", "Donne un mot avec ce katakana"]

    return quiz_text, suggestions


def _format_greeting_response(target_lang: str) -> str:
    """Salutations amicales avec présentation du tuteur."""
    greetings = {
        "ja": "Konnichiwa ! (こんにちは) 🇯🇵 Je suis ton Sensei virtuel.",
        "ko": "Annyeonghaseyo ! (안녕하세요) 🇰🇷 Je suis ton tuteur coréen.",
        "zh": "Nǐ hǎo ! (你好) 🇨🇳 Je suis ton Laoshi de mandarin.",
    }
    intro = greetings.get(target_lang, greetings["ja"])
    return (
        f"### {intro}\n\n"
        "Je suis là pour t'accompagner à ton rythme :\n"
        "- Pose-moi des questions sur la **prononciation** ou les **tons**\n"
        "- Demande-moi l'**ordre des traits** pour dessiner les caractères\n"
        "- Entraîne-toi avec des **phrases utiles** ou des **quiz express**\n\n"
        "Que souhaites-tu explorer aujourd'hui ?"
    )


def _format_general_pedagogical_answer(query: str, target_lang: str, char: Optional[Character]) -> str:
    """Réponse d'aide pédagogique générale."""
    lang_names = {"ja": "Japonais", "ko": "Coréen", "zh": "Mandarin"}
    lang_name = lang_names.get(target_lang, "Langues asiatiques")

    return (
        f"### 💡 Conseil d'apprentissage pour le **{lang_name}**\n\n"
        f"Tu as demandé : *\"{query}\"*\n\n"
        "Pour progresser durablement en langues asiatiques :\n"
        "1. **Répétition active (SRS)** : Révise les caractères chaque jour pendant 5 à 10 minutes.\n"
        "2. **Écoute immersive** : Écoute chaque son plusieurs fois en répétant à voix haute.\n"
        "3. **Mémoire gestuelle** : Écris le caractère à la main en respectant l'ordre des traits pour ancrer sa silhouette."
        + (f"\n\nVeux-tu que nous travaillions spécifiquement sur le caractère **{char.symbol}** ?" if char else "")
    )


def _extract_pronunciation_candidate(text: str, fallback: Optional[str] = None) -> Optional[str]:
    """Extrait un extrait court à prononcer si présent dans la réponse."""
    if fallback:
        return fallback
    # Détection de caractères CJK dans le texte
    cjk_matches = re.findall(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]+", text)
    if cjk_matches:
        # Retourne le premier mot CJK trouvé de moins de 15 caractères
        for match in cjk_matches:
            if len(match) <= 15:
                return match
    return None


def _build_default_suggestions(target_lang: str, char_symbol: Optional[str]) -> List[str]:
    """Suggestions de relance adaptées."""
    if char_symbol:
        return [
            f"Comment prononcer '{char_symbol}' ?",
            f"Quel est l'ordre des traits pour '{char_symbol}' ?",
            f"Donne une phrase avec '{char_symbol}'"
        ]
    if target_lang == "zh":
        return ["Explique les 4 tons du mandarin", "Comment dire 'Bonjour, je m'appelle...' ?", "Quiz HSK 1"]
    if target_lang == "ko":
        return ["Comment lire le Hangeul ?", "Qu'est-ce que le Batchim ?", "Phrases polies indispensables"]
    return ["Différence entre Hiragana et Katakana", "Comment dire merci en japonais ?", "Quiz JLPT N5"]
