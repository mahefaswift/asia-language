/**
 * js/config.js
 * Détection automatique de l'URL du backend (développement local vs Vercel).
 */

export const IS_LOCAL_SEPARATE_BACKEND =
  (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') &&
  window.location.port !== '8000';

export const API_ROOT = IS_LOCAL_SEPARATE_BACKEND
  ? 'http://localhost:8000'
  : window.location.origin;

export const API_BASE = `${API_ROOT}/api/v1`;
