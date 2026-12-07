/**
 * js/tutor.js
 * Contrôleur du Tuteur IA Conversationnel pour AsiaLang.
 * Gère l'interface de chat interactive, l'historique et la communication avec l'API /tutor.
 */

import { playAudio } from './audio.js';
import { API_BASE } from './config.js';

const TUTOR_API = `${API_BASE}/tutor`;

const tutorState = {
  isOpen: false,
  language: 'ja',
  activeCharacter: null,
  history: [],
  isThinking: false,
};

let DOM = {};

/**
 * Initialise le widget du Tuteur IA.
 */
export function initTutor() {
  _cacheDOM();
  _bindEvents();
  _loadSuggestions();
}

function _cacheDOM() {
  DOM = {
    floatingBtn:     document.getElementById('tutorFloatingBtn'),
    drawer:          document.getElementById('tutorDrawer'),
    overlay:         document.getElementById('tutorOverlay'),
    closeBtn:        document.getElementById('tutorCloseBtn'),
    messagesList:    document.getElementById('tutorMessages'),
    form:            document.getElementById('tutorForm'),
    input:           document.getElementById('tutorInput'),
    sendBtn:         document.getElementById('tutorSendBtn'),
    chipsContainer:  document.getElementById('tutorChips'),
    contextBadge:    document.getElementById('tutorContextBadge'),
    providerBadge:   document.getElementById('tutorProviderBadge'),
    langTabs:        document.querySelectorAll('.tutor-lang-tab'),
  };
}

function _bindEvents() {
  if (DOM.floatingBtn) {
    DOM.floatingBtn.addEventListener('click', () => toggleTutor());
  }

  if (DOM.closeBtn) {
    DOM.closeBtn.addEventListener('click', () => closeTutor());
  }

  if (DOM.overlay) {
    DOM.overlay.addEventListener('click', () => closeTutor());
  }

  // Onglets de sélection de langue directement dans le tuteur
  DOM.langTabs?.forEach(tab => {
    tab.addEventListener('click', () => {
      const selectedLang = tab.getAttribute('data-tutor-lang');
      if (selectedLang) {
        switchTutorLanguage(selectedLang, true);
      }
    });
  });

  if (DOM.form) {
    DOM.form.addEventListener('submit', (e) => {
      e.preventDefault();
      const text = DOM.input.value.trim();
      if (text) {
        sendMessage(text);
        DOM.input.value = '';
      }
    });
  }

  // Échap ferme aussi le tiroir du tuteur si ouvert
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && tutorState.isOpen) {
      closeTutor();
    }
  });
}

/**
 * Change explicitement la langue du tuteur avec annonce pédagogique.
 */
export function switchTutorLanguage(langCode, announce = false) {
  if (!['ja', 'ko', 'zh'].includes(langCode)) return;
  const isNewLang = tutorState.language !== langCode;
  tutorState.language = langCode;
  tutorState.activeCharacter = null; // déverrouille le caractère pour basculer sur la nouvelle langue

  _updateTabsUI();
  _updateContextUI();
  _loadSuggestions();

  if (announce) {
    const messages = {
      ja: "🇯🇵 **Mode Japonais activé !** (日本語)\nKonnichiwa ! Je suis ton Sensei de japonais. Pose-moi tes questions sur les syllabaires (Hiragana, Katakana), les Kanji, la grammaire ou la prononciation.",
      ko: "🇰🇷 **Mode Coréen activé !** (한국어)\nAnnyeonghaseyo ! Je suis ton tuteur de coréen. Prêt à travailler le Hangeul (l'alphabet), la prononciation, le Batchim ou les phrases du quotidien ?",
      zh: "🇨🇳 **Mode Mandarin activé !** (普通话)\nNǐ hǎo ! Je suis ton Laoshi de chinois. Explorons ensemble les 4 tons, le Pinyin, les caractères Hanzi et les dialogues utiles !",
    };
    _appendMessage('assistant', messages[langCode], {
      language: langCode,
      pronunciation: langCode === 'ja' ? 'こんにちは' : langCode === 'ko' ? '안녕하세요' : '你好',
    });
  }
}

function _updateTabsUI() {
  document.querySelectorAll('.tutor-lang-tab').forEach(tab => {
    const match = tab.getAttribute('data-tutor-lang') === tutorState.language;
    tab.classList.toggle('active', match);
    tab.setAttribute('aria-selected', match ? 'true' : 'false');
  });
}

/**
 * Met à jour le contexte linguistique du tuteur.
 * @param {string} langCode - 'ja', 'ko', 'zh' ou null
 * @param {string|null} characterSymbol - Symbole étudié (ex: '你')
 */
export function setTutorContext(langCode, characterSymbol = null) {
  if (langCode && ['ja', 'ko', 'zh'].includes(langCode)) {
    tutorState.language = langCode;
  }
  tutorState.activeCharacter = characterSymbol;
  _updateTabsUI();
  _updateContextUI();
  _loadSuggestions();
}

function _updateContextUI() {
  if (!DOM.contextBadge) return;
  const flags = { ja: '🇯🇵 Japonais', ko: '🇰🇷 Coréen', zh: '🇨🇳 Mandarin' };
  let label = flags[tutorState.language] || '🌏 Langues d\'Asie';
  if (tutorState.activeCharacter) {
    label += ` · ${tutorState.activeCharacter}`;
  }
  DOM.contextBadge.textContent = label;
}

/**
 * Ouvre le tuteur, optionnellement avec un caractère spécifique et une question d'ouverture.
 */
export function openTutor(options = {}) {
  const { language, character_symbol, prompt } = options;
  if (language) tutorState.language = language;
  if (character_symbol) tutorState.activeCharacter = character_symbol;

  _updateContextUI();

  if (DOM.drawer) {
    DOM.drawer.removeAttribute('hidden');
    DOM.drawer.classList.add('open');
  }
  if (DOM.overlay) {
    DOM.overlay.removeAttribute('hidden');
    DOM.overlay.classList.add('open');
  }

  tutorState.isOpen = true;

  if (DOM.input) {
    DOM.input.focus();
  }

  // Si premier message ou aucun message, salutation de départ
  if (tutorState.history.length === 0) {
    _sendWelcomeMessage();
  }

  if (prompt) {
    sendMessage(prompt);
  }
}

/**
 * Ferme le tiroir du tuteur.
 */
export function closeTutor() {
  if (DOM.drawer) {
    DOM.drawer.classList.remove('open');
    DOM.drawer.setAttribute('hidden', '');
  }
  if (DOM.overlay) {
    DOM.overlay.classList.remove('open');
    DOM.overlay.setAttribute('hidden', '');
  }
  tutorState.isOpen = false;
}

export function toggleTutor() {
  if (tutorState.isOpen) closeTutor();
  else openTutor();
}

/**
 * Envoie un message au Tuteur IA.
 */
export async function sendMessage(text) {
  if (!text || tutorState.isThinking) return;

  // 1. Ajouter le message utilisateur dans l'interface
  _appendMessage('user', text);
  tutorState.history.push({ role: 'user', content: text });

  // 2. Afficher l'indicateur de réflexion
  tutorState.isThinking = true;
  const thinkingId = _appendThinkingIndicator();

  try {
    const payload = {
      message: text,
      language: tutorState.language,
      character_symbol: tutorState.activeCharacter,
      history: tutorState.history.slice(-6),
    };

    const resp = await fetch(`${TUTOR_API}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!resp.ok) {
      throw new Error(`Erreur ${resp.status} de l'API Tuteur`);
    }

    const data = await resp.json();

    // Retirer le thinking indicator
    _removeThinkingIndicator(thinkingId);

    // Mettre à jour le badge du provider (Gemini / Local Expert)
    if (DOM.providerBadge) {
      DOM.providerBadge.textContent = data.provider === 'gemini' ? '⚡ Gemini 1.5' :
                                      data.provider === 'openai' ? '⚡ GPT-4o' : '🧠 Expert Asie';
    }

    // 3. Ajouter la réponse du tuteur
    _appendMessage('assistant', data.reply, {
      pronunciation: data.pronunciation_text,
      language: data.language || tutorState.language,
    });

    tutorState.history.push({ role: 'assistant', content: data.reply });

    // 4. Mettre à jour les suggestions rapides
    if (Array.isArray(data.suggested_questions) && data.suggested_questions.length > 0) {
      _renderChips(data.suggested_questions);
    }

  } catch (err) {
    _removeThinkingIndicator(thinkingId);
    _appendMessage('assistant', `⚠️ **Désolé**, je n'ai pas pu joindre le serveur API.\n*${err.message}*`);
  } finally {
    tutorState.isThinking = false;
  }
}

function _sendWelcomeMessage() {
  const welcomes = {
    ja: "Konnichiwa ! 🇯🇵 Je suis ton **Sensei IA** pour le Japonais. Pose-moi n'importe quelle question sur les Hiragana, Katakana, Kanji ou la grammaire !",
    ko: "Annyeonghaseyo ! 🇰🇷 Je suis ton **Tuteur IA** pour le Coréen. Prêt à dompter le Hangeul et les dialogues du quotidien ?",
    zh: "Nǐ hǎo ! 🇨🇳 Je suis ton **Laoshi IA** de Mandarin. Pratiquons les tons, les caractères Hanzi et les phrases clés !",
  };
  const msg = welcomes[tutorState.language] || welcomes.ja;
  _appendMessage('assistant', msg);
}

async function _loadSuggestions() {
  try {
    const params = new URLSearchParams();
    if (tutorState.language) params.set('language', tutorState.language);
    if (tutorState.activeCharacter) params.set('character_symbol', tutorState.activeCharacter);

    const res = await fetch(`${TUTOR_API}/suggestions?${params.toString()}`);
    if (res.ok) {
      const suggestions = await res.json();
      _renderChips(suggestions);
    }
  } catch (e) {
    // Échec silencieux des suggestions
  }
}

function _renderChips(suggestions) {
  if (!DOM.chipsContainer) return;
  DOM.chipsContainer.innerHTML = '';
  suggestions.slice(0, 4).forEach(text => {
    const chip = document.createElement('button');
    chip.type = 'button';
    chip.className = 'tutor-chip';
    chip.textContent = text;
    chip.addEventListener('click', () => sendMessage(text));
    DOM.chipsContainer.appendChild(chip);
  });
}

function _appendMessage(role, content, extra = {}) {
  if (!DOM.messagesList) return;

  const msgEl = document.createElement('div');
  msgEl.className = `tutor-msg tutor-msg-${role}`;

  const bubble = document.createElement('div');
  bubble.className = 'tutor-bubble';
  bubble.innerHTML = _formatMarkdown(content);

  // Bouton d'écoute audio si un extrait prononçable est disponible
  if (role === 'assistant' && (extra.pronunciation || extra.language)) {
    const audioText = extra.pronunciation || _findFirstPronounceableWord(content);
    if (audioText) {
      const audioBtn = document.createElement('button');
      audioBtn.type = 'button';
      audioBtn.className = 'tutor-audio-btn';
      audioBtn.title = `Écouter "${audioText}"`;
      audioBtn.innerHTML = '🔊 Écouter';
      audioBtn.addEventListener('click', () => {
        audioBtn.classList.add('playing');
        playAudio(audioText, extra.language || tutorState.language, {
          onEnd: () => audioBtn.classList.remove('playing'),
        });
      });
      bubble.appendChild(audioBtn);
    }
  }

  msgEl.appendChild(bubble);
  DOM.messagesList.appendChild(msgEl);
  _scrollToBottom();
}

function _appendThinkingIndicator() {
  const id = `thinking-${Date.now()}`;
  const el = document.createElement('div');
  el.id = id;
  el.className = 'tutor-msg tutor-msg-assistant thinking';
  el.innerHTML = `
    <div class="tutor-bubble thinking-bubble">
      <span></span><span></span><span></span>
    </div>
  `;
  DOM.messagesList.appendChild(el);
  _scrollToBottom();
  return id;
}

function _removeThinkingIndicator(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

function _scrollToBottom() {
  if (!DOM.messagesList) return;
  DOM.messagesList.scrollTop = DOM.messagesList.scrollHeight;
}

/**
 * Formate un markdown léger (gras, listes, code, retours à la ligne).
 */
function _formatMarkdown(text) {
  if (!text) return '';
  let html = text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/### (.*?)\n/g, '<h4 class="tutor-h">$1</h4>')
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/`([^`]+)`/g, '<code class="tutor-code">$1</code>')
    .replace(/^- (.*)/gm, '<li>$1</li>')
    .replace(/\n\n/g, '<br/><br/>')
    .replace(/\n/g, '<br/>');

  // Envelopper les <li> dans un <ul>
  html = html.replace(/(<li>.*?<\/li>)+/g, '<ul>$&</ul>');
  return html;
}

function _findFirstPronounceableWord(text) {
  // Regex pour trouver des caractères CJK (Japonais, Chinois, Coréen)
  const match = text.match(/[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]{1,10}/);
  return match ? match[0] : null;
}
