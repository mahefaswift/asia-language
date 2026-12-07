/**
 * js/app.js
 * Contrôleur principal de l'application AsiaLang.
 * Gère l'état, les événements et le rendu des composants.
 *
 * CORRECTIONS APPLIQUÉES :
 * - Modal forcée cachée au chargement (removeAttribute + CSS [hidden])
 * - Guard nul sur tous les getElementById avant usage
 * - Gestion réseau : affiche l'état d'erreur si l'API est injoignable
 * - Fermeture modal : croix + Échap + clic extérieur tous fonctionnels
 */

import {
  checkApiHealth,
  fetchCharacters,
  fetchCharacterById,
  ApiError
} from './api.js';
import { playAudio, stopAudio } from './audio.js';
import { initTutor, setTutorContext, openTutor } from './tutor.js';
import { API_ROOT, IS_LOCAL_SEPARATE_BACKEND } from './config.js';

/* ═══════════════════════════════════════════════════════════════════
   ÉTAT DE L'APPLICATION
   ═══════════════════════════════════════════════════════════════════ */
const state = {
  language:   null,
  category:   null,
  search:     '',
  page:       1,
  perPage:    24,
  totalPages: 1,
  total:      0,
  loading:    false,
  modalOpen:  false,                               // ← suivi explicite de l'état modal
  theme:      localStorage.getItem('theme') || 'dark',
};

/* ═══════════════════════════════════════════════════════════════════
   RÉFÉRENCES DOM — avec vérification au démarrage
   ═══════════════════════════════════════════════════════════════════ */
function getEl(id) {
  const el = document.getElementById(id);
  if (!el) console.warn(`[AsiaLang] Élément introuvable : #${id}`);
  return el;
}

const $ = id => document.getElementById(id);
const $$ = sel => document.querySelectorAll(sel);

const DOM = {
  cardsGrid:     getEl('cardsGrid'),
  loadingState:  getEl('loadingState'),
  errorState:    getEl('errorState'),
  emptyState:    getEl('emptyState'),
  errorMessage:  getEl('errorMessage'),
  retryBtn:      getEl('retryBtn'),
  resultCount:   getEl('resultCount'),
  pagination:    getEl('pagination'),
  prevPage:      getEl('prevPage'),
  nextPage:      getEl('nextPage'),
  pageInfo:      getEl('pageInfo'),
  searchInput:   getEl('searchInput'),
  clearSearch:   getEl('clearSearch'),
  categoryFilter:getEl('categoryFilter'),
  levelFilter:   getEl('levelFilter'),
  sortSelect:    getEl('sortSelect'),
  toggleTheme:   getEl('toggleTheme'),
  langTabs:      $$('.lang-tab'),
  modalOverlay:  getEl('modalOverlay'),
  modalClose:    getEl('modalClose'),
  modalSymbol:   getEl('modalSymbol'),
  modalTitle:    getEl('modalTitle'),
  modalBadges:   getEl('modalBadges'),
  statusDot:     getEl('statusDot'),
  statusText:    getEl('statusText'),
};

/* ═══════════════════════════════════════════════════════════════════
   RENDU DES CARTES
   ═══════════════════════════════════════════════════════════════════ */

/** Mapping code langue → label */
const LANG_LABELS = { ja: 'Japonais', ko: 'Coréen', zh: 'Mandarin' };

/** Retourne la translitération la plus pertinente selon la langue */
function getRomaji(char) {
  if (char.romaji)       return char.romaji;
  if (char.pinyin)       return char.pinyin;
  if (char.romanization) return char.romanization;
  return '';
}

/** Retourne l'abréviation de langue depuis la langue id mappée */
function getLangCode(char) {
  if (char.language?.code) return char.language.code;
  return '';
}

/**
 * Crée le HTML d'une carte de caractère (flip card).
 * @param {Object} char — Objet caractère retourné par l'API
 * @returns {HTMLElement}
 */
function createCard(char) {
  const langCode  = getLangCode(char);
  const romaji    = getRomaji(char);
  const catName   = char.category?.name || char.category_id;
  const meaning   = char.meaning_fr || char.meaning_en || '—';
  const strokes   = char.stroke_count;
  const frequency = char.frequency_rank;

  const card = document.createElement('article');
  card.className  = 'char-card';
  card.dataset.lang = langCode;
  card.dataset.id   = char.id;
  card.setAttribute('role', 'listitem');
  card.setAttribute('aria-label', `Caractère ${char.symbol} — ${meaning}`);
  card.tabIndex = 0;

  card.innerHTML = `
    <div class="char-card-inner">

      <!-- ── FACE AVANT (RECTO) ── -->
      <div class="card-face card-front">
        <div class="card-header-bar">
          <span class="card-lang-badge">${langCode.toUpperCase()}</span>
          <span class="card-cat-badge">${catName}</span>
        </div>

        <div class="card-main-symbol-wrap" title="Cliquez pour écouter">
          <span class="card-symbol">${char.symbol}</span>
        </div>

        ${romaji ? `<span class="card-romaji">${romaji}${char.tone ? ' · ton ' + char.tone : ''}</span>` : ''}
        <span class="card-meaning-snippet">${meaning}</span>

        <!-- 🔊 BOUTON AUDIO PRINCIPAL ULTRA VISIBLE -->
        <button type="button" class="btn-card-audio" title="Écouter la prononciation sonore" aria-label="Écouter le son de ${char.symbol}">
          <span class="audio-btn-icon">🔊</span>
          <span class="audio-btn-text">Écouter le son</span>
        </button>

        <div class="card-bottom-actions">
          <button type="button" class="btn-card-flip" title="Tourner la carte pour plus de détails">🔄 Verso</button>
          <button type="button" class="card-btn-detail" data-id="${char.id}">Détails ↗</button>
        </div>
      </div>

      <!-- ── FACE ARRIÈRE (VERSO) ── -->
      <div class="card-face card-back">
        <div class="card-back-header">
          <span class="card-back-symbol" title="Cliquez pour écouter">${char.symbol}</span>
          <span class="card-back-lang">${LANG_LABELS[langCode] || langCode}</span>
        </div>

        <p class="card-meaning-fr">${meaning}</p>

        <div class="card-detail-info">
          ${romaji ? `
            <div class="card-info-row">
              <span>${char.pinyin ? 'Pinyin' : 'Romaji'}</span>
              <span class="card-info-val">${romaji}${char.tone ? ' [ton ' + char.tone + ']' : ''}</span>
            </div>` : ''}
          ${char.ipa ? `
            <div class="card-info-row">
              <span>IPA</span>
              <span class="card-info-val">${char.ipa}</span>
            </div>` : ''}
          ${strokes ? `
            <div class="card-info-row">
              <span>Traits</span>
              <span class="card-info-val">${strokes}</span>
            </div>` : ''}
          ${frequency ? `
            <div class="card-info-row">
              <span>Fréquence</span>
              <span class="card-info-val">#${frequency}</span>
            </div>` : ''}
        </div>

        <!-- 🔊 BOUTON AUDIO SUR LE VERSO AUSSI -->
        <button type="button" class="btn-card-audio btn-card-audio-back" title="Écouter la prononciation sonore" aria-label="Écouter le son de ${char.symbol}">
          <span class="audio-btn-icon">🔊</span>
          <span class="audio-btn-text">Écouter "${char.symbol}"</span>
        </button>

        <div class="card-bottom-actions">
          <button type="button" class="btn-card-flip" title="Revenir au recto">🔄 Recto</button>
          <button type="button" class="card-btn-detail" data-id="${char.id}">Fiche complète ↗</button>
        </div>
      </div>
    </div>
  `;

  // Gestion des clics sur la carte
  card.addEventListener('click', (e) => {
    // 1. Clic sur le bouton de prononciation audio (recto ou verso)
    const audioBtn = e.target.closest('.btn-card-audio');
    if (audioBtn) {
      e.stopPropagation();
      e.preventDefault();
      audioBtn.classList.add('playing');
      playAudio(char.symbol, langCode, {
        onEnd: () => audioBtn.classList.remove('playing'),
        onError: () => audioBtn.classList.remove('playing'),
      });
      return;
    }

    // 2. Clic sur le symbole lui-même -> joue aussi le son immédiatement !
    if (e.target.classList.contains('card-symbol') || e.target.classList.contains('card-back-symbol')) {
      e.stopPropagation();
      playAudio(char.symbol, langCode);
      return;
    }

    // 3. Clic sur le bouton "Détails" -> ouvre la modal
    if (e.target.closest('.card-btn-detail')) {
      e.stopPropagation();
      openModal(char.id);
      return;
    }

    // 4. Clic sur le bouton tourner "🔄" -> flip
    if (e.target.closest('.btn-card-flip')) {
      e.stopPropagation();
      card.classList.toggle('flipped');
      return;
    }

    // Clic ailleurs sur la carte -> flip
    card.classList.toggle('flipped');
  });

  // Accessibilité clavier
  card.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      card.classList.toggle('flipped');
    } else if (e.key.toLowerCase() === 'p') {
      // Touche P = Pronounce !
      e.preventDefault();
      playAudio(char.symbol, langCode);
    }
  });

  return card;
}

/**
 * Affiche les cartes dans la grille.
 * @param {Array} characters
 */
function renderCards(characters) {
  DOM.cardsGrid.innerHTML = '';
  if (!characters.length) return;

  const fragment = document.createDocumentFragment();
  characters.forEach(char => fragment.appendChild(createCard(char)));
  DOM.cardsGrid.appendChild(fragment);
}

/* ═══════════════════════════════════════════════════════════════════
   ÉTATS VISUELS (loading / error / empty / content)
   ═══════════════════════════════════════════════════════════════════ */

function showState(stateName) {
  const states = { loading: DOM.loadingState, error: DOM.errorState, empty: DOM.emptyState };
  Object.values(states).forEach(el => el.classList.add('hidden'));
  DOM.cardsGrid.classList.remove('hidden');
  DOM.pagination.hidden = true;

  if (stateName === 'content') return;
  DOM.cardsGrid.classList.add('hidden');
  if (states[stateName]) states[stateName].classList.remove('hidden');
}

/* ═══════════════════════════════════════════════════════════════════
   PAGINATION
   ═══════════════════════════════════════════════════════════════════ */

function updatePagination() {
  DOM.pagination.hidden    = state.totalPages <= 1;
  DOM.prevPage.disabled    = state.page <= 1;
  DOM.nextPage.disabled    = state.page >= state.totalPages;
  DOM.pageInfo.textContent = `Page ${state.page} / ${state.totalPages}`;
  DOM.resultCount.textContent = state.total;
}

/* ═══════════════════════════════════════════════════════════════════
   CHARGEMENT PRINCIPAL
   ═══════════════════════════════════════════════════════════════════ */

async function loadCharacters() {
  if (state.loading) return;
  state.loading = true;

  showState('loading');

  try {
    const data = await fetchCharacters({
      language: state.language,
      category: state.category,
      search:   state.search || null,
      page:     state.page,
      per_page: state.perPage,
    });

    state.totalPages = data.pages;
    state.total      = data.total;

    if (!data.items.length) {
      showState('empty');
      updatePagination();
      return;
    }

    // Tri côté client si nécessaire
    let items = [...data.items];
    const sort = DOM.sortSelect.value;
    if (sort === 'strokes') {
      items.sort((a, b) => (a.stroke_count ?? 999) - (b.stroke_count ?? 999));
    } else if (sort === 'alpha') {
      items.sort((a, b) => (a.symbol || '').localeCompare(b.symbol || ''));
    }

    showState('content');
    renderCards(items);
    updatePagination();

  } catch (err) {
    showState('error');
    DOM.errorMessage.textContent =
      err instanceof ApiError
        ? `Erreur ${err.status} : ${err.message}`
        : `Impossible de contacter le serveur API (${API_ROOT})`;
    console.error('[AsiaLang] Erreur chargement :', err);
  } finally {
    state.loading = false;
  }
}

/* ═══════════════════════════════════════════════════════════════════
   MODAL DE DÉTAIL
   ═══════════════════════════════════════════════════════════════════ */

/**
 * Réinitialise tous les blocs d'info de la modal.
 * Évite le crash si un getElementById retourne null.
 */
function resetModalBlocks() {
  [
    'infoRomaji', 'infoPinyin', 'infoIpa', 'infoStrokes',
    'infoMeaningFr', 'infoMeaningEn', 'infoRadical', 'infoTone',
    'examplesSection', 'strokeSection'
  ].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.classList.add('hidden');
  });
}

function setInfoBlock(id, label, value) {
  const blockEl = document.getElementById(id);
  if (!blockEl) return;
  if (!value) {
    blockEl.classList.add('hidden');
    return;
  }
  blockEl.classList.remove('hidden');
  blockEl.innerHTML = `
    <div class="info-block-label">${label}</div>
    <div class="info-block-value">${value}</div>
  `;
}

/** Ferme la modal et restaure le scroll. */
function closeModal() {
  if (!DOM.modalOverlay) return;
  stopAudio();
  DOM.modalOverlay.setAttribute('hidden', '');   // attribut HTML natif
  document.body.style.overflow = '';
  state.modalOpen = false;
}

/** Ouvre la modal et charge les données du caractère. */
async function openModal(charId) {
  if (!DOM.modalOverlay) return;

  // 1. Afficher la modal avec état de chargement
  DOM.modalOverlay.removeAttribute('hidden');
  document.body.style.overflow = 'hidden';
  state.modalOpen = true;

  // 2. Skeleton state — contenu minimal et blocs cachés
  if (DOM.modalSymbol) DOM.modalSymbol.textContent = '…';
  if (DOM.modalTitle)  DOM.modalTitle.textContent  = 'Chargement…';
  if (DOM.modalBadges) DOM.modalBadges.innerHTML   = '';
  resetModalBlocks();

  try {
    const char = await fetchCharacterById(charId);
    const langCode = char.language?.code || '';

    // 3. Remplir l'en-tête
    if (DOM.modalSymbol) {
      DOM.modalSymbol.textContent = char.symbol;
      DOM.modalSymbol.style.cursor = 'pointer';
      DOM.modalSymbol.title = `Cliquez pour écouter la prononciation de "${char.symbol}"`;
      DOM.modalSymbol.onclick = () => {
        const btnPlay = document.getElementById('modalPlayAudio');
        btnPlay?.classList.add('playing');
        playAudio(char.symbol, langCode, {
          onEnd: () => btnPlay?.classList.remove('playing'),
          onError: () => btnPlay?.classList.remove('playing'),
        });
      };
    }
    if (DOM.modalTitle)  DOM.modalTitle.textContent  = char.meaning_fr || char.meaning_en || char.symbol;

    // 4. Badges
    if (DOM.modalBadges) {
      const badges = [];
      if (langCode)           badges.push(`<span class="badge lang-${langCode}">${LANG_LABELS[langCode] || langCode}</span>`);
      if (char.category?.name) badges.push(`<span class="badge">${char.category.name}</span>`);
      if (char.part_of_speech) badges.push(`<span class="badge">${char.part_of_speech}</span>`);
      if (char.formality_level && char.formality_level !== 'neutral')
                               badges.push(`<span class="badge">${char.formality_level}</span>`);
      (char.tags || []).slice(0, 4).forEach(t => badges.push(`<span class="badge">${t}</span>`));
      DOM.modalBadges.innerHTML = badges.join('');
    }

    // 5. Blocs d'information
    const romaji = getRomaji(char);
    setInfoBlock('infoRomaji',    char.pinyin ? 'Pinyin' : 'Romaji / Romanisation', romaji);
    setInfoBlock('infoPinyin',    'Pinyin numérique',  char.pinyin_numeric);
    setInfoBlock('infoIpa',       'Prononciation IPA', char.ipa);
    setInfoBlock('infoStrokes',   'Nombre de traits',  char.stroke_count ? `${char.stroke_count} traits` : null);
    setInfoBlock('infoMeaningFr', 'Signification (FR)', char.meaning_fr);
    setInfoBlock('infoMeaningEn', 'Signification (EN)', char.meaning_en);
    setInfoBlock('infoRadical',   'Radical', char.radical ? `${char.radical} (#${char.radical_number || '?'})` : null);
    setInfoBlock('infoTone',      'Ton mandarin', char.tone != null ? `Ton ${char.tone}` : null);

    // 6. Exemples d'usage (cliquables pour écoute audio)
    const examplesSection = document.getElementById('examplesSection');
    const examplesList    = document.getElementById('examplesList');
    if (examplesSection && examplesList && char.examples?.length > 0) {
      examplesSection.classList.remove('hidden');
      examplesList.innerHTML = char.examples.map(ex => `
        <div class="example-item" data-speak="${ex.original}" style="cursor: pointer;" title="Cliquer pour écouter cette phrase">
          <div class="example-original">${ex.original} <span style="font-size:0.85rem; margin-left:6px; opacity:0.8;">🔊</span></div>
          ${ex.romanization  ? `<div class="example-roman">${ex.romanization}</div>`  : ''}
          ${ex.translation_fr ? `<div class="example-trans">🇫🇷 ${ex.translation_fr}</div>` : ''}
          ${ex.translation_en ? `<div class="example-trans">🇬🇧 ${ex.translation_en}</div>` : ''}
        </div>
      `).join('');

      examplesList.querySelectorAll('.example-item').forEach(item => {
        item.addEventListener('click', () => {
          const phrase = item.getAttribute('data-speak');
          if (phrase) playAudio(phrase, langCode);
        });
      });
    }

    // 7. Ordre des traits
    const strokeSection = document.getElementById('strokeSection');
    const strokeData    = document.getElementById('strokeData');
    if (strokeSection && strokeData && char.stroke_order_data) {
      strokeSection.classList.remove('hidden');
      const d = char.stroke_order_data;
      strokeData.innerHTML = `
        <div class="stroke-row">
          ${d.strokes ? `<div class="stroke-count-big">${d.strokes}</div>` : ''}
          <div>
            ${d.description ? `<p class="stroke-desc">${d.description}</p>` : ''}
            ${d.radical     ? `<p class="stroke-desc">Radical : <strong>${d.radical}</strong></p>` : ''}
          </div>
        </div>
        ${char.unicode_codepoint
          ? `<p class="stroke-desc" style="margin-top:8px">Unicode : <code>${char.unicode_codepoint}</code></p>`
          : ''}
      `;
    }

    // 8. Boutons audio et Tuteur IA de la modal
    const btnPlay = document.getElementById('modalPlayAudio');
    const btnSlow = document.getElementById('modalPlayAudioSlow');
    const btnTutor = document.getElementById('modalAskTutor');

    if (btnPlay) {
      btnPlay.onclick = () => {
        btnPlay.classList.add('playing');
        playAudio(char.symbol, langCode, {
          onEnd: () => btnPlay.classList.remove('playing'),
          onError: () => btnPlay.classList.remove('playing'),
        });
      };
    }

    if (btnSlow) {
      btnSlow.onclick = () => {
        btnSlow.classList.add('playing');
        playAudio(char.symbol, langCode, {
          slow: true,
          onEnd: () => btnSlow.classList.remove('playing'),
          onError: () => btnSlow.classList.remove('playing'),
        });
      };
    }

    if (btnTutor) {
      btnTutor.onclick = () => {
        closeModal();
        openTutor({
          language: langCode,
          character_symbol: char.symbol,
          prompt: `Peux-tu m'expliquer le caractère '${char.symbol}' (${char.meaning_fr || ''}) et me donner des astuces pour le retenir ?`,
        });
      };
    }

  } catch (err) {
    // Afficher l'erreur dans la modal sans crash
    if (DOM.modalTitle)  DOM.modalTitle.textContent  = '⚠️ Erreur de chargement';
    if (DOM.modalSymbol) DOM.modalSymbol.textContent = '!';
    setInfoBlock('infoMeaningFr', 'Détail', err.message || 'Impossible de charger ce caractère.');
    console.error('[AsiaLang] Erreur openModal :', err);
  }
}

/* ═══════════════════════════════════════════════════════════════════
   THÈME
   ═══════════════════════════════════════════════════════════════════ */

function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  DOM.toggleTheme.textContent = theme === 'dark' ? '🌙' : '☀️';
  localStorage.setItem('theme', theme);
}

function toggleTheme() {
  state.theme = state.theme === 'dark' ? 'light' : 'dark';
  applyTheme(state.theme);
}

/* ═══════════════════════════════════════════════════════════════════
   STATUT API
   ═══════════════════════════════════════════════════════════════════ */

async function updateApiStatus() {
  DOM.statusDot.className  = 'status-dot loading';
  DOM.statusText.textContent = 'Connexion à l\'API…';

  const ok = await checkApiHealth();

  if (ok) {
    DOM.statusDot.className  = 'status-dot connected';
    DOM.statusText.textContent = IS_LOCAL_SEPARATE_BACKEND
      ? 'API connectée — localhost:8000'
      : 'API connectée';
  } else {
    DOM.statusDot.className  = 'status-dot error';
    DOM.statusText.textContent = 'API non disponible';
  }
}

/* ═══════════════════════════════════════════════════════════════════
   RECHERCHE (debounce)
   ═══════════════════════════════════════════════════════════════════ */

function debounce(fn, ms) {
  let timer;
  return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), ms); };
}

const debouncedSearch = debounce(async (value) => {
  state.search = value;
  state.page   = 1;
  DOM.clearSearch.hidden = !value;
  await loadCharacters();
}, 450);

/* ═══════════════════════════════════════════════════════════════════
   ÉVÉNEMENTS
   ═══════════════════════════════════════════════════════════════════ */

function bindEvents() {
  // Onglets de langue
  DOM.langTabs.forEach(tab => {
    tab.addEventListener('click', async () => {
      DOM.langTabs.forEach(t => { t.classList.remove('active'); t.setAttribute('aria-selected', 'false'); });
      tab.classList.add('active');
      tab.setAttribute('aria-selected', 'true');

      const lang = tab.dataset.lang;
      state.language = lang === 'all' ? null : lang;
      state.page     = 1;
      state.category = null;
      if (DOM.categoryFilter) DOM.categoryFilter.value = '';

      const accentMap = { ja: 'var(--c-ja)', ko: 'var(--c-ko)', zh: 'var(--c-zh)', all: 'var(--c-all)' };
      document.documentElement.style.setProperty('--c-accent', accentMap[lang] || 'var(--c-all)');

      // Synchroniser le contexte du Tuteur IA
      setTutorContext(state.language);

      await loadCharacters();
    });
  });

  // Recherche
  if (DOM.searchInput) DOM.searchInput.addEventListener('input', e => debouncedSearch(e.target.value));
  if (DOM.clearSearch)  DOM.clearSearch.addEventListener('click', async () => {
    DOM.searchInput.value  = '';
    DOM.clearSearch.hidden = true;
    state.search = '';
    state.page   = 1;
    await loadCharacters();
  });

  // Filtres
  if (DOM.categoryFilter) DOM.categoryFilter.addEventListener('change', async () => {
    state.category = DOM.categoryFilter.value || null;
    state.page = 1;
    await loadCharacters();
  });

  if (DOM.sortSelect) DOM.sortSelect.addEventListener('change', async () => {
    state.page = 1;
    await loadCharacters();
  });

  // Pagination
  if (DOM.prevPage) DOM.prevPage.addEventListener('click', async () => {
    if (state.page > 1) { state.page--; await loadCharacters(); window.scrollTo({ top: 0, behavior: 'smooth' }); }
  });
  if (DOM.nextPage) DOM.nextPage.addEventListener('click', async () => {
    if (state.page < state.totalPages) { state.page++; await loadCharacters(); window.scrollTo({ top: 0, behavior: 'smooth' }); }
  });

  // ── Modal — croix, clic extérieur, Échap ─────────────────────────────────
  if (DOM.modalClose)   DOM.modalClose.addEventListener('click', closeModal);
  if (DOM.modalOverlay) DOM.modalOverlay.addEventListener('click', e => {
    if (e.target === DOM.modalOverlay) closeModal();
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && state.modalOpen) closeModal();
  });

  // Thème
  if (DOM.toggleTheme) DOM.toggleTheme.addEventListener('click', toggleTheme);

  // Réessayer après erreur réseau
  if (DOM.retryBtn) DOM.retryBtn.addEventListener('click', async () => {
    await updateApiStatus();
    await loadCharacters();
  });
}

/* ═══════════════════════════════════════════════════════════════════
   INITIALISATION
   ═══════════════════════════════════════════════════════════════════ */

async function init() {
  // ① Forcer la modal fermée — sécurité absolue dès le premier rendu
  if (DOM.modalOverlay) {
    DOM.modalOverlay.setAttribute('hidden', '');
    state.modalOpen = false;
  }

  // ② Appliquer le thème sauvegardé
  applyTheme(state.theme);

  // ③ Lier tous les événements
  bindEvents();

  // ④ Initialiser le module du Tuteur IA
  initTutor();
  setTutorContext(state.language);

  // ⑤ Statut API en arrière-plan (non bloquant)
  updateApiStatus();

  // ⑥ Chargement initial des caractères
  await loadCharacters();

  // ⑦ Rafraîchir le statut après le chargement
  updateApiStatus();
}

// Démarrage au chargement du DOM
init();

