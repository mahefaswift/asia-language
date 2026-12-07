/**
 * js/api.js
 * Couche d'abstraction pour toutes les communications avec l'API FastAPI.
 * Utilise fetch() avec gestion d'erreurs et timeout.
 */

import { API_BASE, API_ROOT } from './config.js';

const TIMEOUT_MS = 6000;

/**
 * fetch() avec timeout automatique.
 * Wrappe TOUTES les erreurs réseau en ApiError pour une gestion uniforme.
 */
async function fetchWithTimeout(url, options = {}, timeoutMs = TIMEOUT_MS) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, { ...options, signal: controller.signal });
    clearTimeout(timer);

    if (!response.ok) {
      const body = await response.json().catch(() => ({ detail: response.statusText }));
      throw new ApiError(response.status, body.detail || 'Erreur API inconnue');
    }
    return await response.json();

  } catch (err) {
    clearTimeout(timer);

    // Timeout AbortController
    if (err.name === 'AbortError') {
      throw new ApiError(408, 'Délai dépassé — le serveur ne répond pas (timeout).');
    }
    // Erreur réseau (serveur éteint, CORS, etc.) → TypeError natif
    if (err instanceof TypeError) {
      throw new ApiError(0, `Impossible de contacter le serveur API (${API_ROOT}).`);
    }
    // Re-lancer si déjà ApiError
    throw err;
  }
}

/** Classe d'erreur API personnalisée */
export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
    this.name   = 'ApiError';
  }
}

/**
 * Vérifie si l'API FastAPI est disponible.
 * @returns {Promise<boolean>}
 */
export async function checkApiHealth() {
  try {
    // URL fixe — pas de calcul dynamique qui peut produire '/health' seul
    const data = await fetchWithTimeout(`${API_ROOT}/health`, {}, 3000);
    return data?.status === 'healthy';
  } catch {
    return false;
  }
}

/**
 * Récupère la liste des langues disponibles.
 * @returns {Promise<Array>}
 */
export async function fetchLanguages() {
  return fetchWithTimeout(`${API_BASE}/languages/`);
}

/**
 * Récupère les catégories d'une langue.
 * @param {string} langCode — 'ja', 'ko', 'zh'
 * @returns {Promise<Array>}
 */
export async function fetchCategories(langCode) {
  return fetchWithTimeout(`${API_BASE}/languages/${langCode}/categories`);
}

/**
 * Récupère la liste paginée des caractères avec filtres.
 * @param {Object} params
 * @param {string|null} params.language  — Code langue (ja, ko, zh) ou null
 * @param {string|null} params.category  — Code catégorie ou null
 * @param {string|null} params.search    — Terme de recherche ou null
 * @param {number}      params.page      — Numéro de page (défaut: 1)
 * @param {number}      params.per_page  — Résultats par page (défaut: 24)
 * @returns {Promise<{total, page, per_page, pages, items: Array}>}
 */
export async function fetchCharacters({ language = null, category = null, search = null, page = 1, per_page = 24 } = {}) {
  const params = new URLSearchParams();
  if (language)  params.set('language', language);
  if (category)  params.set('category', category);
  if (search)    params.set('search', search);
  params.set('page', page);
  params.set('per_page', per_page);

  return fetchWithTimeout(`${API_BASE}/characters/?${params.toString()}`);
}

/**
 * Récupère le détail complet d'un caractère par son ID.
 * @param {number} id
 * @returns {Promise<Object>}
 */
export async function fetchCharacterById(id) {
  return fetchWithTimeout(`${API_BASE}/characters/${id}`);
}
