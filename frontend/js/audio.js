/**
 * js/audio.js
 * Module de gestion de la prononciation audio pour AsiaLang.
 * Architecture hybride :
 * 1. Web Speech API (zéro latence, synthèse native dans le navigateur)
 * 2. Serveur FastAPI TTS fallback (/api/v1/audio/speak via gTTS)
 */

import { API_BASE } from './config.js';

const BACKEND_BASE = API_BASE;

// Mapping ISO -> BCP 47 pour Web Speech API
const SPEECH_LANG_MAP = {
  ja: 'ja-JP',
  ko: 'ko-KR',
  zh: 'zh-CN',
};

let currentAudio = null;

/**
 * Joue la prononciation d'un texte dans une langue donnée.
 * @param {string} text - Le caractère ou texte à prononcer
 * @param {string} lang - 'ja', 'ko' ou 'zh'
 * @param {Object} options - { slow: boolean, onStart: Function, onEnd: Function, onError: Function }
 */
export async function playAudio(text, lang = 'ja', options = {}) {
  const { slow = false, onStart, onEnd, onError } = options;
  const cleanText = (text || '').trim();

  if (!cleanText) return;

  stopAudio();

  // Tentative 1 : Web Speech API si disponible
  if ('speechSynthesis' in window) {
    try {
      const bcpLang = SPEECH_LANG_MAP[lang.toLowerCase()] || 'ja-JP';
      const utterance = new SpeechSynthesisUtterance(cleanText);
      utterance.lang = bcpLang;
      utterance.rate = slow ? 0.65 : 0.95; // Débit adapté à l'apprentissage
      utterance.pitch = 1.0;

      // Recherche d'une voix native appropriée
      const voices = window.speechSynthesis.getVoices();
      const matchVoice = voices.find(v => v.lang.startsWith(lang.toLowerCase()) || v.lang === bcpLang);
      if (matchVoice) {
        utterance.voice = matchVoice;
      }

      utterance.onstart = () => {
        if (typeof onStart === 'function') onStart();
      };

      utterance.onend = () => {
        if (typeof onEnd === 'function') onEnd();
      };

      utterance.onerror = (e) => {
        console.warn('[Audio] Web Speech API a rencontré un souci, bascule sur le backend TTS', e);
        _playViaBackend(cleanText, lang, slow, onStart, onEnd, onError);
      };

      window.speechSynthesis.speak(utterance);
      return;
    } catch (e) {
      console.warn('[Audio] Exception Web Speech, bascule backend :', e);
    }
  }

  // Tentative 2 : Backend FastAPI TTS Stream
  _playViaBackend(cleanText, lang, slow, onStart, onEnd, onError);
}

/**
 * Fallback audio via l'API FastAPI backend (/api/v1/audio/speak).
 */
function _playViaBackend(text, lang, slow, onStart, onEnd, onError) {
  try {
    const encoded = encodeURIComponent(text);
    const audioUrl = `${BACKEND_BASE}/audio/speak?text=${encoded}&lang=${lang}&slow=${slow ? 'true' : 'false'}`;

    currentAudio = new Audio(audioUrl);

    currentAudio.onplay = () => {
      if (typeof onStart === 'function') onStart();
    };

    currentAudio.onended = () => {
      currentAudio = null;
      if (typeof onEnd === 'function') onEnd();
    };

    currentAudio.onerror = (err) => {
      console.error('[Audio] Erreur de lecture backend :', err);
      currentAudio = null;
      if (typeof onError === 'function') onError(err);
      if (typeof onEnd === 'function') onEnd();
    };

    currentAudio.play().catch(err => {
      console.warn('[Audio] Autoplay bloqué ou erreur play() :', err);
      if (typeof onEnd === 'function') onEnd();
    });
  } catch (err) {
    if (typeof onError === 'function') onError(err);
  }
}

/**
 * Arrête toute lecture audio en cours.
 */
export function stopAudio() {
  if ('speechSynthesis' in window && window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
  }
  if (currentAudio) {
    currentAudio.pause();
    currentAudio.currentTime = 0;
    currentAudio = null;
  }
}
