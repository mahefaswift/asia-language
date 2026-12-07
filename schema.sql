-- ============================================================
--  Asia Language Learning App — Schéma MySQL Complet
--  Langues : Mandarin (ZH), Coréen (KO), Japonais (JA)
--  Encodage : UTF8MB4 (supporte les caractères CJK complets)
-- ============================================================

CREATE DATABASE IF NOT EXISTS asia_language
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE asia_language;

-- ============================================================
-- 0. TYPES DE RÉFÉRENCE
-- ============================================================

-- Langues supportées par l'application
CREATE TABLE languages (
    id            TINYINT UNSIGNED  NOT NULL AUTO_INCREMENT,
    code          CHAR(2)           NOT NULL COMMENT 'Code ISO 639-1 : zh, ko, ja',
    name          VARCHAR(50)       NOT NULL COMMENT 'Nom humain : Mandarin, Coréen, Japonais',
    native_name   VARCHAR(50)       NOT NULL COMMENT 'Nom dans la langue elle-même',
    flag_emoji    CHAR(4)           NULL     COMMENT '🇨🇳 🇰🇷 🇯🇵',
    is_active     TINYINT(1)        NOT NULL DEFAULT 1,
    created_at    TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_lang_code (code)
) ENGINE=InnoDB COMMENT='Langues disponibles dans l\'application';

-- Catégories de caractères (Hiragana, Katakana, Kanji, Hangeul, Hanzi…)
CREATE TABLE character_categories (
    id            SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    language_id   TINYINT UNSIGNED  NOT NULL,
    code          VARCHAR(30)       NOT NULL COMMENT 'katakana, hiragana, kanji, hangeul, hanzi, pinyin…',
    name          VARCHAR(80)       NOT NULL,
    description   TEXT              NULL,
    display_order TINYINT UNSIGNED  NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    UNIQUE KEY uq_cat_lang_code (language_id, code),
    CONSTRAINT fk_cat_language FOREIGN KEY (language_id) REFERENCES languages(id)
) ENGINE=InnoDB COMMENT='Systèmes d\'écriture par langue';

-- Niveaux JLPT / HSK / TOPIK pour hiérarchiser la difficulté
CREATE TABLE proficiency_levels (
    id            TINYINT UNSIGNED  NOT NULL AUTO_INCREMENT,
    language_id   TINYINT UNSIGNED  NOT NULL,
    system_name   VARCHAR(20)       NOT NULL COMMENT 'JLPT, HSK, TOPIK',
    level_code    VARCHAR(10)       NOT NULL COMMENT 'N5, N4, HSK1, TOPIK1…',
    level_number  TINYINT UNSIGNED  NOT NULL,
    description   VARCHAR(200)      NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_level (language_id, system_name, level_code),
    CONSTRAINT fk_level_language FOREIGN KEY (language_id) REFERENCES languages(id)
) ENGINE=InnoDB COMMENT='Référentiels de niveaux par langue';

-- ============================================================
-- 1. UTILISATEURS & AUTHENTIFICATION
-- ============================================================

CREATE TABLE users (
    id                BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    username          VARCHAR(50)       NOT NULL,
    email             VARCHAR(255)      NOT NULL,
    password_hash     VARCHAR(255)      NOT NULL COMMENT 'bcrypt / argon2id',
    display_name      VARCHAR(100)      NULL,
    avatar_url        VARCHAR(500)      NULL,
    native_language   CHAR(2)           NOT NULL DEFAULT 'fr' COMMENT 'Langue maternelle ISO 639-1',
    timezone          VARCHAR(50)       NOT NULL DEFAULT 'UTC',
    is_active         TINYINT(1)        NOT NULL DEFAULT 1,
    is_verified       TINYINT(1)        NOT NULL DEFAULT 0,
    last_login_at     TIMESTAMP         NULL,
    created_at        TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_user_email    (email),
    UNIQUE KEY uq_user_username (username)
) ENGINE=InnoDB COMMENT='Comptes utilisateurs';

-- Langues qu'un utilisateur apprend
CREATE TABLE user_languages (
    id              BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    user_id         BIGINT UNSIGNED   NOT NULL,
    language_id     TINYINT UNSIGNED  NOT NULL,
    current_level   VARCHAR(10)       NULL     COMMENT 'N5, HSK1, etc.',
    started_at      DATE              NOT NULL DEFAULT (CURRENT_DATE),
    is_primary      TINYINT(1)        NOT NULL DEFAULT 0 COMMENT 'Langue principale de l\'utilisateur',
    PRIMARY KEY (id),
    UNIQUE KEY uq_user_lang (user_id, language_id),
    CONSTRAINT fk_ul_user     FOREIGN KEY (user_id)     REFERENCES users(id)     ON DELETE CASCADE,
    CONSTRAINT fk_ul_language FOREIGN KEY (language_id) REFERENCES languages(id)
) ENGINE=InnoDB COMMENT='Langues suivies par chaque utilisateur';

-- Tokens de session / refresh JWT
CREATE TABLE user_sessions (
    id              BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    user_id         BIGINT UNSIGNED   NOT NULL,
    token_hash      VARCHAR(255)      NOT NULL COMMENT 'SHA-256 du refresh token',
    device_info     VARCHAR(255)      NULL,
    ip_address      VARCHAR(45)       NULL COMMENT 'IPv4 ou IPv6',
    expires_at      TIMESTAMP         NOT NULL,
    created_at      TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_token_hash (token_hash),
    CONSTRAINT fk_session_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='Sessions actives / refresh tokens';

-- ============================================================
-- 2. CARACTÈRES & CONTENU MULTILINGUE
-- ============================================================

-- Table centrale des caractères
CREATE TABLE characters (
    id                  BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    language_id         TINYINT UNSIGNED  NOT NULL,
    category_id         SMALLINT UNSIGNED NOT NULL,
    proficiency_id      TINYINT UNSIGNED  NULL      COMMENT 'Niveau JLPT/HSK/TOPIK associé',

    -- Le symbole lui-même
    symbol              VARCHAR(10)       NOT NULL  COMMENT 'Ex : ア, 안, 你',
    unicode_codepoint   VARCHAR(20)       NULL      COMMENT 'Ex : U+30A2',

    -- Translitérations
    romaji              VARCHAR(50)       NULL      COMMENT 'Romanisation japonaise (Hepburn)',
    romanization        VARCHAR(50)       NULL      COMMENT 'Romanisation générique (pinyin, RR…)',
    pinyin              VARCHAR(50)       NULL      COMMENT 'Pinyin avec tons pour le mandarin (nǐ hǎo)',
    pinyin_numeric      VARCHAR(50)       NULL      COMMENT 'Pinyin numérique : ni3 hao3',
    jyutping            VARCHAR(50)       NULL      COMMENT 'Cantonais jyutping',

    -- Prononciation & sens
    ipa                 VARCHAR(100)      NULL      COMMENT 'Transcription IPA',
    tone                TINYINT UNSIGNED  NULL      COMMENT 'Ton mandarin 1-4 (+ 0 = neutre)',
    meaning_native      TEXT              NULL      COMMENT 'Signification dans la langue cible',
    meaning_fr          TEXT              NULL      COMMENT 'Traduction française',
    meaning_en          TEXT              NULL      COMMENT 'Traduction anglaise',
    part_of_speech      VARCHAR(30)       NULL      COMMENT 'nom, verbe, adjectif, particule…',
    formality_level     ENUM('formal','neutral','informal','slang') NULL DEFAULT 'neutral',

    -- Médias
    audio_url           VARCHAR(500)      NULL      COMMENT 'Chemin vers le fichier audio .mp3/.ogg',
    audio_slow_url      VARCHAR(500)      NULL      COMMENT 'Version ralentie pour débutants',
    image_url           VARCHAR(500)      NULL      COMMENT 'Image mnémotechnique optionnelle',

    -- Ordre des traits (stroke order) — données JSON
    -- Format attendu : {"strokes": 8, "order": [[{x,y}, ...], ...], "svg_path": "..."}
    stroke_order_data   JSON              NULL      COMMENT 'Données d\'ordre des traits (JSON)',
    stroke_count        TINYINT UNSIGNED  NULL      COMMENT 'Nombre de traits (dénombrement rapide)',
    svg_url             VARCHAR(500)      NULL      COMMENT 'SVG animé de l\'ordre des traits',

    -- Relations entre caractères
    traditional_form    VARCHAR(10)       NULL      COMMENT 'Forme traditionnelle (pour le mandarin)',
    simplified_form     VARCHAR(10)       NULL      COMMENT 'Forme simplifiée',
    radical             VARCHAR(10)       NULL      COMMENT 'Radical kanji/hanzi',
    radical_number      SMALLINT UNSIGNED NULL      COMMENT 'Numéro de radical (1-214)',

    -- Méta
    frequency_rank      INT UNSIGNED      NULL      COMMENT 'Rang de fréquence dans la langue (1=plus fréquent)',
    tags                JSON              NULL      COMMENT '["salutation","courant","JLPT-N5"]',
    is_published        TINYINT(1)        NOT NULL DEFAULT 1,
    created_at          TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_char_symbol (language_id, category_id, symbol),
    INDEX idx_char_language  (language_id),
    INDEX idx_char_category  (category_id),
    INDEX idx_char_romaji    (romaji),
    INDEX idx_char_pinyin    (pinyin),
    INDEX idx_char_frequency (frequency_rank),
    FULLTEXT INDEX ft_char_meanings (meaning_fr, meaning_en, meaning_native),

    CONSTRAINT fk_char_language    FOREIGN KEY (language_id)    REFERENCES languages(id),
    CONSTRAINT fk_char_category    FOREIGN KEY (category_id)    REFERENCES character_categories(id),
    CONSTRAINT fk_char_proficiency FOREIGN KEY (proficiency_id) REFERENCES proficiency_levels(id)
) ENGINE=InnoDB COMMENT='Table centrale des caractères multilingues';

-- Exemples de mots/phrases utilisant un caractère
CREATE TABLE character_examples (
    id              BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    character_id    BIGINT UNSIGNED   NOT NULL,
    original        VARCHAR(500)      NOT NULL COMMENT 'Phrase/mot en langue cible',
    romanization    VARCHAR(500)      NULL,
    translation_fr  VARCHAR(500)      NULL,
    translation_en  VARCHAR(500)      NULL,
    audio_url       VARCHAR(500)      NULL,
    difficulty      ENUM('beginner','intermediate','advanced') NOT NULL DEFAULT 'beginner',
    source          VARCHAR(200)      NULL COMMENT 'Source : manuel, livre, etc.',
    created_at      TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_ex_character (character_id),
    CONSTRAINT fk_ex_character FOREIGN KEY (character_id) REFERENCES characters(id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='Exemples d\'usage des caractères';

-- Mnémotechniques pour aider la mémorisation
CREATE TABLE mnemonics (
    id              BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    character_id    BIGINT UNSIGNED   NOT NULL,
    user_id         BIGINT UNSIGNED   NULL      COMMENT 'NULL = mnémotechnique officielle',
    content         TEXT              NOT NULL  COMMENT 'Histoire / association visuelle',
    language        CHAR(2)           NOT NULL DEFAULT 'fr' COMMENT 'Langue du mnémotechnique',
    upvotes         INT UNSIGNED      NOT NULL DEFAULT 0,
    created_at      TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_mnem_character (character_id),
    CONSTRAINT fk_mnem_character FOREIGN KEY (character_id) REFERENCES characters(id) ON DELETE CASCADE,
    CONSTRAINT fk_mnem_user     FOREIGN KEY (user_id)      REFERENCES users(id)      ON DELETE SET NULL
) ENGINE=InnoDB COMMENT='Mnémotechniques officielles et communautaires';

-- ============================================================
-- 3. LEÇONS & DECKS DE RÉVISION
-- ============================================================

CREATE TABLE lessons (
    id              BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    language_id     TINYINT UNSIGNED  NOT NULL,
    proficiency_id  TINYINT UNSIGNED  NULL,
    title           VARCHAR(200)      NOT NULL,
    description     TEXT              NULL,
    lesson_order    SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    is_free         TINYINT(1)        NOT NULL DEFAULT 1,
    created_at      TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    CONSTRAINT fk_lesson_language    FOREIGN KEY (language_id)    REFERENCES languages(id),
    CONSTRAINT fk_lesson_proficiency FOREIGN KEY (proficiency_id) REFERENCES proficiency_levels(id)
) ENGINE=InnoDB COMMENT='Leçons structurées par langue et niveau';

-- Relation N:N entre leçons et caractères
CREATE TABLE lesson_characters (
    lesson_id       BIGINT UNSIGNED   NOT NULL,
    character_id    BIGINT UNSIGNED   NOT NULL,
    display_order   SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (lesson_id, character_id),
    CONSTRAINT fk_lc_lesson     FOREIGN KEY (lesson_id)     REFERENCES lessons(id)    ON DELETE CASCADE,
    CONSTRAINT fk_lc_character  FOREIGN KEY (character_id)  REFERENCES characters(id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='Caractères inclus dans chaque leçon';

-- ============================================================
-- 4. SUIVI DE PROGRESSION UTILISATEUR
-- ============================================================

-- Progression par caractère (algorithme SRS — Spaced Repetition System)
CREATE TABLE user_character_progress (
    id                  BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    user_id             BIGINT UNSIGNED   NOT NULL,
    character_id        BIGINT UNSIGNED   NOT NULL,

    -- Statistiques brutes
    times_seen          INT UNSIGNED      NOT NULL DEFAULT 0,
    times_correct       INT UNSIGNED      NOT NULL DEFAULT 0,
    times_incorrect     INT UNSIGNED      NOT NULL DEFAULT 0,
    streak_current      SMALLINT UNSIGNED NOT NULL DEFAULT 0  COMMENT 'Série correcte actuelle',
    streak_best         SMALLINT UNSIGNED NOT NULL DEFAULT 0  COMMENT 'Meilleure série',

    -- SRS (compatible algorithme SM-2 / FSRS)
    srs_level           TINYINT UNSIGNED  NOT NULL DEFAULT 0  COMMENT '0=nouveau, 8=maîtrisé',
    ease_factor         DECIMAL(4,2)      NOT NULL DEFAULT 2.50 COMMENT 'Facteur de facilité SM-2',
    interval_days       SMALLINT UNSIGNED NOT NULL DEFAULT 1  COMMENT 'Intervalle de révision en jours',
    next_review_at      TIMESTAMP         NULL     COMMENT 'Prochaine révision planifiée',
    last_reviewed_at    TIMESTAMP         NULL,

    -- Scores
    recognition_score   TINYINT UNSIGNED  NULL     COMMENT 'Reconnaissance (0-100)',
    writing_score       TINYINT UNSIGNED  NULL     COMMENT 'Score d\'écriture (0-100)',
    audio_score         TINYINT UNSIGNED  NULL     COMMENT 'Score d\'écoute (0-100)',

    created_at          TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_progress (user_id, character_id),
    INDEX idx_progress_next_review (user_id, next_review_at),
    INDEX idx_progress_srs_level   (user_id, srs_level),

    CONSTRAINT fk_prog_user      FOREIGN KEY (user_id)      REFERENCES users(id)      ON DELETE CASCADE,
    CONSTRAINT fk_prog_character FOREIGN KEY (character_id) REFERENCES characters(id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='Progression SRS par utilisateur et par caractère';

-- Historique détaillé de chaque session d'exercice
CREATE TABLE review_sessions (
    id              BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    user_id         BIGINT UNSIGNED   NOT NULL,
    language_id     TINYINT UNSIGNED  NOT NULL,
    session_type    ENUM('flashcard','writing','listening','quiz','story') NOT NULL DEFAULT 'flashcard',
    started_at      TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at        TIMESTAMP         NULL,
    duration_sec    SMALLINT UNSIGNED NULL     COMMENT 'Durée totale en secondes',
    cards_reviewed  SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    cards_correct   SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    xp_earned       SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    INDEX idx_session_user (user_id, started_at),
    CONSTRAINT fk_sess_user     FOREIGN KEY (user_id)     REFERENCES users(id)     ON DELETE CASCADE,
    CONSTRAINT fk_sess_language FOREIGN KEY (language_id) REFERENCES languages(id)
) ENGINE=InnoDB COMMENT='Historique des sessions de révision';

-- Détail de chaque réponse dans une session
CREATE TABLE review_answers (
    id              BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    session_id      BIGINT UNSIGNED   NOT NULL,
    character_id    BIGINT UNSIGNED   NOT NULL,
    answer_type     ENUM('recognition','writing','audio','meaning') NOT NULL,
    is_correct      TINYINT(1)        NOT NULL,
    response_time_ms SMALLINT UNSIGNED NULL    COMMENT 'Temps de réponse en millisecondes',
    user_answer     VARCHAR(200)      NULL     COMMENT 'Ce que l\'utilisateur a saisi',
    answered_at     TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_answer_session   (session_id),
    INDEX idx_answer_character (character_id),
    CONSTRAINT fk_ans_session   FOREIGN KEY (session_id)   REFERENCES review_sessions(id) ON DELETE CASCADE,
    CONSTRAINT fk_ans_character FOREIGN KEY (character_id) REFERENCES characters(id)
) ENGINE=InnoDB COMMENT='Réponses individuelles dans chaque session';

-- Progression par leçon
CREATE TABLE user_lesson_progress (
    id              BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    user_id         BIGINT UNSIGNED   NOT NULL,
    lesson_id       BIGINT UNSIGNED   NOT NULL,
    status          ENUM('not_started','in_progress','completed') NOT NULL DEFAULT 'not_started',
    score           TINYINT UNSIGNED  NULL      COMMENT 'Score final de la leçon (0-100)',
    completed_at    TIMESTAMP         NULL,
    created_at      TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_user_lesson (user_id, lesson_id),
    CONSTRAINT fk_ulp_user   FOREIGN KEY (user_id)   REFERENCES users(id)   ON DELETE CASCADE,
    CONSTRAINT fk_ulp_lesson FOREIGN KEY (lesson_id) REFERENCES lessons(id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='Progression des utilisateurs par leçon';

-- Statistiques journalières agrégées (pour graphiques de progression)
CREATE TABLE daily_stats (
    id              BIGINT UNSIGNED   NOT NULL AUTO_INCREMENT,
    user_id         BIGINT UNSIGNED   NOT NULL,
    language_id     TINYINT UNSIGNED  NOT NULL,
    stat_date       DATE              NOT NULL,
    xp_earned       SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    cards_reviewed  SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    cards_correct   SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    minutes_studied SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    streak_day      SMALLINT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'Jour de la série consécutive',
    new_chars_seen  SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    UNIQUE KEY uq_daily_stats (user_id, language_id, stat_date),
    CONSTRAINT fk_daily_user     FOREIGN KEY (user_id)     REFERENCES users(id)     ON DELETE CASCADE,
    CONSTRAINT fk_daily_language FOREIGN KEY (language_id) REFERENCES languages(id)
) ENGINE=InnoDB COMMENT='Statistiques journalières agrégées par utilisateur';

-- Succès / badges débloqués
CREATE TABLE achievements (
    id              INT UNSIGNED      NOT NULL AUTO_INCREMENT,
    code            VARCHAR(50)       NOT NULL,
    name            VARCHAR(100)      NOT NULL,
    description     TEXT              NULL,
    icon_url        VARCHAR(500)      NULL,
    xp_reward       SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    UNIQUE KEY uq_achievement_code (code)
) ENGINE=InnoDB COMMENT='Catalogue des succès';

CREATE TABLE user_achievements (
    user_id         BIGINT UNSIGNED   NOT NULL,
    achievement_id  INT UNSIGNED      NOT NULL,
    unlocked_at     TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, achievement_id),
    CONSTRAINT fk_ua_user        FOREIGN KEY (user_id)        REFERENCES users(id)        ON DELETE CASCADE,
    CONSTRAINT fk_ua_achievement FOREIGN KEY (achievement_id) REFERENCES achievements(id)
) ENGINE=InnoDB COMMENT='Succès débloqués par utilisateur';

-- ============================================================
-- 5. SEED DATA — DONNÉES DE TEST
-- ============================================================

-- 5.1 Langues
INSERT INTO languages (code, name, native_name, flag_emoji) VALUES
  ('ja', 'Japonais',  '日本語', '🇯🇵'),
  ('ko', 'Coréen',    '한국어', '🇰🇷'),
  ('zh', 'Mandarin',  '普通话', '🇨🇳');

-- 5.2 Catégories de caractères
INSERT INTO character_categories (language_id, code, name, description, display_order) VALUES
  -- Japonais
  (1, 'hiragana', 'Hiragana', 'Syllabaire japonais de base (courbes douces)', 1),
  (1, 'katakana', 'Katakana', 'Syllabaire japonais pour les mots étrangers (traits angulaires)', 2),
  (1, 'kanji',    'Kanji',    'Caractères idéographiques sino-japonais', 3),
  -- Coréen
  (2, 'hangeul',  'Hangeul',  'Alphabet syllabique coréen', 1),
  -- Mandarin
  (3, 'hanzi_sim',  'Hanzi simplifié',    'Caractères chinois simplifiés (RPC)', 1),
  (3, 'hanzi_trad', 'Hanzi traditionnel', 'Caractères chinois traditionnels (Taiwan/HK)', 2),
  (3, 'pinyin',     'Pinyin',             'Romanisation officielle du mandarin', 3);

-- 5.3 Niveaux de compétence
INSERT INTO proficiency_levels (language_id, system_name, level_code, level_number, description) VALUES
  -- JLPT Japonais
  (1, 'JLPT', 'N5', 5, 'Débutant absolu — ~800 mots, 100 kanji'),
  (1, 'JLPT', 'N4', 4, 'Élémentaire — ~1500 mots, 300 kanji'),
  (1, 'JLPT', 'N3', 3, 'Intermédiaire — ~3750 mots, 650 kanji'),
  (1, 'JLPT', 'N2', 2, 'Avancé — ~6000 mots, 1000 kanji'),
  (1, 'JLPT', 'N1', 1, 'Maîtrise — ~10000 mots, 2000 kanji'),
  -- HSK Mandarin
  (3, 'HSK', 'HSK1', 1, 'HSK Niveau 1 — 150 mots'),
  (3, 'HSK', 'HSK2', 2, 'HSK Niveau 2 — 300 mots'),
  (3, 'HSK', 'HSK3', 3, 'HSK Niveau 3 — 600 mots'),
  -- TOPIK Coréen
  (2, 'TOPIK', 'TOPIK1', 1, 'TOPIK I — Débutant'),
  (2, 'TOPIK', 'TOPIK2', 2, 'TOPIK II — Intermédiaire/Avancé');

-- ============================================================
-- 5.4 KATAKANA — Les 5 voyelles de base
-- ============================================================
-- category_id = 2 (katakana), language_id = 1 (ja), proficiency_id = 1 (JLPT-N5)
INSERT INTO characters
  (language_id, category_id, proficiency_id, symbol, unicode_codepoint,
   romaji, romanization, ipa, stroke_count,
   meaning_fr, meaning_en, meaning_native,
   stroke_order_data, frequency_rank, tags)
VALUES
  (1, 2, 1, 'ア', 'U+30A2',
   'a', 'a', '/a/', 2,
   'Voyelle [a] — syllabaire Katakana', 'Vowel [a] — Katakana syllabary', NULL,
   '{"strokes": 2, "description": "Trait diagonal haut-gauche, puis trait horizontal"}',
   1, '["voyelle","katakana","JLPT-N5","débutant"]'),

  (1, 2, 1, 'イ', 'U+30A4',
   'i', 'i', '/i/', 2,
   'Voyelle [i] — syllabaire Katakana', 'Vowel [i] — Katakana syllabary', NULL,
   '{"strokes": 2, "description": "Trait diagonal gauche, puis trait diagonal droit plus court"}',
   2, '["voyelle","katakana","JLPT-N5","débutant"]'),

  (1, 2, 1, 'ウ', 'U+30A6',
   'u', 'u', '/ɯ/', 3,
   'Voyelle [u] — syllabaire Katakana', 'Vowel [u] — Katakana syllabary', NULL,
   '{"strokes": 3, "description": "Trait horizontal, trait vertical, puis trait final avec crochet"}',
   3, '["voyelle","katakana","JLPT-N5","débutant"]'),

  (1, 2, 1, 'エ', 'U+30A8',
   'e', 'e', '/e/', 3,
   'Voyelle [e] — syllabaire Katakana', 'Vowel [e] — Katakana syllabary', NULL,
   '{"strokes": 3, "description": "Trait horizontal haut, trait vertical, trait horizontal bas"}',
   4, '["voyelle","katakana","JLPT-N5","débutant"]'),

  (1, 2, 1, 'オ', 'U+30AA',
   'o', 'o', '/o/', 3,
   'Voyelle [o] — syllabaire Katakana', 'Vowel [o] — Katakana syllabary', NULL,
   '{"strokes": 3, "description": "Trait horizontal, trait vertical, puis trait diagonal final"}',
   5, '["voyelle","katakana","JLPT-N5","débutant"]');

-- Quelques consonnes Katakana courantes
INSERT INTO characters
  (language_id, category_id, proficiency_id, symbol, unicode_codepoint,
   romaji, romanization, ipa, stroke_count,
   meaning_fr, meaning_en,
   stroke_order_data, frequency_rank, tags)
VALUES
  (1, 2, 1, 'カ', 'U+30AB',
   'ka', 'ka', '/ka/', 2,
   'Syllabe [ka] — Katakana', 'Syllable [ka] — Katakana',
   '{"strokes": 2, "description": "Trait horizontal, puis trait diagonal vers le bas-droite"}',
   6, '["katakana","JLPT-N5","ka-row"]'),

  (1, 2, 1, 'キ', 'U+30AD',
   'ki', 'ki', '/ki/', 3,
   'Syllabe [ki] — Katakana', 'Syllable [ki] — Katakana',
   '{"strokes": 3, "description": "Deux traits horizontaux et un vertical"}',
   7, '["katakana","JLPT-N5","ka-row"]'),

  (1, 2, 1, 'ク', 'U+30AF',
   'ku', 'ku', '/kɯ/', 2,
   'Syllabe [ku] — Katakana', 'Syllable [ku] — Katakana',
   '{"strokes": 2, "description": "Angle ouvert vers la droite"}',
   8, '["katakana","JLPT-N5","ka-row"]'),

  (1, 2, 1, 'サ', 'U+30B5',
   'sa', 'sa', '/sa/', 3,
   'Syllabe [sa] — Katakana', 'Syllable [sa] — Katakana',
   '{"strokes": 3, "description": "Deux traits horizontaux et un diagonal"}',
   9, '["katakana","JLPT-N5","sa-row"]'),

  (1, 2, 1, 'ン', 'U+30F3',
   'n', 'n', '/n/', 2,
   'Consonne nasale finale [n] — Katakana', 'Nasal final consonant [n] — Katakana',
   '{"strokes": 2, "description": "Trait diagonal puis courbe vers le bas"}',
   10, '["katakana","JLPT-N5","consonnes","finale"]');

-- ============================================================
-- 5.5 HANGEUL — Consonnes et voyelles de base
-- ============================================================
-- category_id = 4 (hangeul), language_id = 2 (ko), proficiency_id = 9 (TOPIK1)
INSERT INTO characters
  (language_id, category_id, proficiency_id, symbol, unicode_codepoint,
   romanization, ipa, stroke_count,
   meaning_fr, meaning_en, meaning_native,
   stroke_order_data, frequency_rank, tags)
VALUES
  -- Consonnes initiales (Jamo)
  (2, 4, 9, 'ㄱ', 'U+3131',
   'g/k', '/k/', 2,
   'Consonne Hangeul [g/k] — forme de l\'angle droit (comme un « coude »)', 'Consonant [g/k] — right angle shape', '기역 (giyeok)',
   '{"strokes": 2, "description": "Trait horizontal, puis trait vertical vers le bas depuis l extrémité droite"}',
   1, '["hangeul","jamo","consonne","TOPIK1","débutant"]'),

  (2, 4, 9, 'ㄴ', 'U+3134',
   'n', '/n/', 2,
   'Consonne Hangeul [n] — forme en L inversé', 'Consonant [n] — reversed L shape', '니은 (nieun)',
   '{"strokes": 2, "description": "Trait vertical, puis trait horizontal vers la droite"}',
   2, '["hangeul","jamo","consonne","TOPIK1","débutant"]'),

  (2, 4, 9, 'ㅁ', 'U+3141',
   'm', '/m/', 4,
   'Consonne Hangeul [m] — forme carrée (bouche)', 'Consonant [m] — square shape (mouth)', '미음 (mieum)',
   '{"strokes": 4, "description": "Quatre traits formant un carré fermé"}',
   3, '["hangeul","jamo","consonne","TOPIK1","débutant"]'),

  (2, 4, 9, 'ㅅ', 'U+3145',
   's', '/s/', 2,
   'Consonne Hangeul [s] — forme de dent', 'Consonant [s] — tooth shape', '시옷 (siot)',
   '{"strokes": 2, "description": "Deux traits diagonaux se rejoignant en pointe (comme une dent)"}',
   4, '["hangeul","jamo","consonne","TOPIK1","débutant"]'),

  (2, 4, 9, 'ㅇ', 'U+3147',
   'ng/silent', '/ŋ/', 1,
   'Consonne Hangeul [ø/ng] — cercle (silencieux en initiale)', 'Consonant [ø/ng] — circle (silent in initial position)', '이응 (ieung)',
   '{"strokes": 1, "description": "Cercle complet tracé dans le sens horaire"}',
   5, '["hangeul","jamo","consonne","TOPIK1","débutant"]'),

  -- Voyelles (Jamo)
  (2, 4, 9, 'ㅏ', 'U+314F',
   'a', '/a/', 2,
   'Voyelle Hangeul [a] — trait vertical avec tiret à droite', 'Vowel [a] — vertical line with right tick', '아 (a)',
   '{"strokes": 2, "description": "Grand trait vertical, puis petit trait horizontal à droite"}',
   6, '["hangeul","jamo","voyelle","TOPIK1","débutant"]'),

  (2, 4, 9, 'ㅣ', 'U+3163',
   'i', '/i/', 1,
   'Voyelle Hangeul [i] — trait vertical simple', 'Vowel [i] — single vertical line', '이 (i)',
   '{"strokes": 1, "description": "Un seul trait vertical"}',
   7, '["hangeul","jamo","voyelle","TOPIK1","débutant"]'),

  (2, 4, 9, 'ㅗ', 'U+3157',
   'o', '/o/', 2,
   'Voyelle Hangeul [o] — trait horizontal avec tiret en haut', 'Vowel [o] — horizontal line with top tick', '오 (o)',
   '{"strokes": 2, "description": "Petit trait vertical au centre, puis grand trait horizontal"}',
   8, '["hangeul","jamo","voyelle","TOPIK1","débutant"]'),

  (2, 4, 9, 'ㅜ', 'U+315C',
   'u', '/u/', 2,
   'Voyelle Hangeul [u] — trait horizontal avec tiret en bas', 'Vowel [u] — horizontal line with bottom tick', '우 (u)',
   '{"strokes": 2, "description": "Grand trait horizontal, puis petit trait vertical vers le bas"}',
   9, '["hangeul","jamo","voyelle","TOPIK1","débutant"]'),

  (2, 4, 9, 'ㅡ', 'U+3161',
   'eu', '/ɯ/', 1,
   'Voyelle Hangeul [eu] — trait horizontal simple', 'Vowel [eu] — single horizontal line', '으 (eu)',
   '{"strokes": 1, "description": "Un seul trait horizontal"}',
   10, '["hangeul","jamo","voyelle","TOPIK1","débutant"]');

-- Syllabes complètes Hangeul (mots de base)
INSERT INTO characters
  (language_id, category_id, proficiency_id, symbol, unicode_codepoint,
   romanization, ipa, stroke_count,
   meaning_fr, meaning_en, meaning_native,
   stroke_order_data, frequency_rank, tags)
VALUES
  (2, 4, 9, '가', 'U+AC00',
   'ga', '/ka/', 3,
   'Syllabe [ga] — première syllabe du tableau Hangeul, "aller" en contexte', 'Syllable [ga] — first Hangul syllable block', NULL,
   '{"strokes": 3, "description": "ㄱ + ㅏ : consonne + voyelle"}',
   100, '["hangeul","syllabe","TOPIK1"]'),

  (2, 4, 9, '나', 'U+B098',
   'na', '/na/', 3,
   'Syllabe [na] — pronom "je/moi" (informel)', 'Syllable [na] — informal pronoun "I/me"', '나 (na)',
   '{"strokes": 3, "description": "ㄴ + ㅏ"}',
   50, '["hangeul","syllabe","TOPIK1","pronom","courant"]'),

  (2, 4, 9, '안녕', 'U+C548 U+B155',
   'annyeong', '/an.njʌŋ/', 10,
   'Bonjour / Salut (informel)', 'Hello / Hi (informal)', '안녕 (annyeong)',
   '{"strokes": 10, "description": "안 (an) + 녕 (nyeong)"}',
   20, '["hangeul","salutation","TOPIK1","courant","débutant"]');

-- ============================================================
-- 5.6 MANDARIN — Caractères Hanzi simplifiés essentiels
-- ============================================================
-- category_id = 5 (hanzi_sim), language_id = 3 (zh), proficiency_id = 6 (HSK1)
INSERT INTO characters
  (language_id, category_id, proficiency_id, symbol, unicode_codepoint,
   pinyin, pinyin_numeric, romanization, ipa, tone, stroke_count,
   meaning_fr, meaning_en, meaning_native,
   traditional_form, radical, radical_number,
   stroke_order_data, frequency_rank, tags)
VALUES
  (3, 5, 6, '你', 'U+4F60',
   'nǐ', 'ni3', 'nǐ', '/ni²¹⁴/', 3, 7,
   'Tu / Vous (informel)', 'You (informal)', '你好 (nǐ hǎo) = bonjour',
   '你', '人', 9,
   '{"strokes": 7, "radical": "人 (personne)", "description": "亻(radical) + 尔 (toi ancien)"}',
   10, '["hanzi","pronoms","HSK1","débutant","courant"]'),

  (3, 5, 6, '好', 'U+597D',
   'hǎo', 'hao3', 'hǎo', '/xau²¹⁴/', 3, 6,
   'Bon / Bien / Bonjour (dans 你好)', 'Good / Well / Hello (in 你好)', '好',
   '好', '女', 38,
   '{"strokes": 6, "radical": "女 (femme)", "description": "女 (femme) + 子 (enfant) = harmonie, bien"}',
   15, '["hanzi","adjectif","HSK1","débutant","courant","salutation"]'),

  (3, 5, 6, '我', 'U+6211',
   'wǒ', 'wo3', 'wǒ', '/wo²¹⁴/', 3, 7,
   'Je / Moi', 'I / Me', '我',
   '我', '戈', 62,
   '{"strokes": 7, "radical": "戈 (hallebarde)", "description": "Main tenant une hallebarde — je me défends"}',
   5, '["hanzi","pronom","HSK1","débutant","courant"]'),

  (3, 5, 6, '是', 'U+662F',
   'shì', 'shi4', 'shì', '/ʂɨ⁵¹/', 4, 9,
   'Être / Est (verbe copule)', 'To be / Is (copula)', '是',
   '是', '日', 72,
   '{"strokes": 9, "radical": "日 (soleil)", "description": "日 (soleil/jour) + 正 (correct) = ce qui est vrai"}',
   3, '["hanzi","verbe","copule","HSK1","débutant","grammaire"]'),

  (3, 5, 6, '不', 'U+4E0D',
   'bù', 'bu4', 'bù', '/pu⁵¹/', 4, 4,
   'Non / Ne pas (négation)', 'No / Not (negation)', '不',
   '不', '一', 1,
   '{"strokes": 4, "radical": "一 (un)", "description": "Oiseau qui s\'envole vers le haut — non/refus"}',
   2, '["hanzi","négation","adverbe","HSK1","débutant","grammaire","courant"]'),

  (3, 5, 6, '人', 'U+4EBA',
   'rén', 'ren2', 'rén', '/ʐən³⁵/', 2, 2,
   'Personne / Être humain', 'Person / Human being', '人',
   '人', '人', 9,
   '{"strokes": 2, "radical": "人 (personne)", "description": "Idéogramme pictographique d\'un homme marchant"}',
   1, '["hanzi","nom","radical","HSK1","débutant","pictogramme"]'),

  (3, 5, 6, '大', 'U+5927',
   'dà', 'da4', 'dà', '/ta⁵¹/', 4, 3,
   'Grand / Gros / Beaucoup', 'Big / Large / Great', '大',
   '大', '大', 37,
   '{"strokes": 3, "radical": "大 (grand)", "description": "Personne avec les bras écartés = grand"}',
   25, '["hanzi","adjectif","radical","HSK1","débutant","pictogramme"]'),

  (3, 5, 6, '中', 'U+4E2D',
   'zhōng', 'zhong1', 'zhōng', '/ʈʂuŋ⁵⁵/', 1, 4,
   'Milieu / Centre / Chine (dans 中国)', 'Middle / Center / China (in 中国)', '中',
   '中', '丨', 2,
   '{"strokes": 4, "radical": "丨 (trait vertical)", "description": "Rectangle avec une flèche au centre — au milieu"}',
   8, '["hanzi","nom","adjectif","HSK1","géographie","Chine","courant"]'),

  (3, 5, 6, '国', 'U+56FD',
   'guó', 'guo2', 'guó', '/kuo³⁵/', 2, 8,
   'Pays / Nation / État', 'Country / Nation / State', '国',
   '國', '囗', 31,
   '{"strokes": 8, "radical": "囗 (enclos/frontière)", "description": "Jade (玉) à l\'intérieur d\'une frontière = précieux territoire"}',
   12, '["hanzi","nom","HSK1","géographie","courant"]'),

  (3, 5, 6, '学', 'U+5B66',
   'xué', 'xue2', 'xué', '/ɕye³⁵/', 2, 8,
   'Apprendre / Étudier / École', 'Learn / Study / School', '学',
   '學', '子', 39,
   '{"strokes": 8, "radical": "子 (enfant)", "description": "Mains qui guident un enfant sous un toit = apprendre"}',
   18, '["hanzi","verbe","nom","HSK1","éducation","courant"]');

-- ============================================================
-- 5.7 EXEMPLES DE MOTS / PHRASES
-- ============================================================
INSERT INTO character_examples (character_id, original, romanization, translation_fr, translation_en, difficulty) VALUES
  -- Exemples pour 你 (id=16 dans notre ordre d insertion)
  ((SELECT id FROM characters WHERE symbol='你' AND language_id=3),
   '你好！', 'nǐ hǎo!', 'Bonjour !', 'Hello!', 'beginner'),
  ((SELECT id FROM characters WHERE symbol='你' AND language_id=3),
   '你是谁？', 'nǐ shì shéi?', 'Qui es-tu ?', 'Who are you?', 'beginner'),

  -- Exemples pour 我
  ((SELECT id FROM characters WHERE symbol='我' AND language_id=3),
   '我是法国人。', 'Wǒ shì Fǎguó rén.', 'Je suis français(e).', 'I am French.', 'beginner'),
  ((SELECT id FROM characters WHERE symbol='我' AND language_id=3),
   '我学中文。', 'Wǒ xué Zhōngwén.', 'J\'apprends le chinois.', 'I study Chinese.', 'beginner'),

  -- Exemples pour 안녕 (Coréen)
  ((SELECT id FROM characters WHERE symbol='안녕' AND language_id=2),
   '안녕하세요!', 'Annyeonghaseyo!', 'Bonjour ! (formel)', 'Hello! (formal)', 'beginner'),
  ((SELECT id FROM characters WHERE symbol='안녕' AND language_id=2),
   '안녕히 가세요.', 'Annyeonghi gaseyo.', 'Au revoir ! (à celui qui part)', 'Goodbye! (to the one leaving)', 'beginner'),

  -- Exemples pour ア (Katakana)
  ((SELECT id FROM characters WHERE symbol='ア' AND language_id=1),
   'アイスクリーム', 'aisukurīmu', 'Glace (crème glacée)', 'Ice cream', 'beginner'),
  ((SELECT id FROM characters WHERE symbol='ア' AND language_id=1),
   'アメリカ', 'Amerika', 'Amérique / États-Unis', 'America / United States', 'beginner');

-- ============================================================
-- 5.8 MNÉMOTECHNIQUES OFFICIELLES
-- ============================================================
INSERT INTO mnemonics (character_id, user_id, content, language) VALUES
  ((SELECT id FROM characters WHERE symbol='ア' AND language_id=1), NULL,
   'Imaginez un homme (ア) assis avec les jambes croisées qui dit « ah ! » de surprise.', 'fr'),
  ((SELECT id FROM characters WHERE symbol='人' AND language_id=3), NULL,
   'Deux jambes qui marchent — c''est une personne (人 rén) vue de côté.', 'fr'),
  ((SELECT id FROM characters WHERE symbol='大' AND language_id=3), NULL,
   'Un homme (人) qui écarte grands les bras pour montrer quelque chose de GRAND (大 dà).', 'fr'),
  ((SELECT id FROM characters WHERE symbol='ㄱ' AND language_id=2), NULL,
   'ㄱ ressemble à un coude plié — comme un genou (« G »enou) — prononcez [g/k].', 'fr'),
  ((SELECT id FROM characters WHERE symbol='ㅇ' AND language_id=2), NULL,
   'ㅇ est un cercle vide — en position initiale, il est silencieux (rien à dire !).', 'fr');

-- ============================================================
-- 5.9 SUCCÈS / BADGES DE BASE
-- ============================================================
INSERT INTO achievements (code, name, description, xp_reward) VALUES
  ('first_character',    'Premier Pas',       'Apprendre son premier caractère', 10),
  ('streak_3',           'Régularité Bronze', '3 jours consécutifs d\'étude', 20),
  ('streak_7',           'Régularité Argent', '7 jours consécutifs d\'étude', 50),
  ('streak_30',          'Régularité Or',     '30 jours consécutifs d\'étude', 200),
  ('katakana_complete',  'Katakana Master',   'Maîtriser les 46 katakana de base', 100),
  ('hiragana_complete',  'Hiragana Master',   'Maîtriser les 46 hiragana de base', 100),
  ('hangeul_complete',   'Hangeul Master',    'Maîtriser les 40 jamo Hangeul', 100),
  ('hsk1_complete',      'HSK 1 Validé',      'Maîtriser les 150 mots HSK Niveau 1', 150),
  ('speed_demon',        'Vitesse Éclair',    'Répondre en moins de 2 secondes 10 fois de suite', 75),
  ('perfect_session',    'Session Parfaite',  'Obtenir 100% dans une session de révision', 50);

-- ============================================================
-- FIN DU SCRIPT
-- ============================================================
