// Shared by the pages of the class trial. English is written in the pages, other languages come from texts.py.
const $ = id => document.getElementById(id);
let words = {};

function t(text, values = {}) {
  return (words[text] || text).replace(/\{(\w+)\}/g, (_, name) => values[name]);
}

function translate(lang, dictionary) {
  words = dictionary;
  document.documentElement.lang = lang;
  for (const node of document.querySelectorAll('[data-t]')) {
    node.dataset.t = node.dataset.t || node.textContent;
    node.textContent = t(node.dataset.t);
  }
  for (const node of document.querySelectorAll('[data-label]'))
    node.setAttribute('aria-label', t(node.dataset.label));
}

// Values that survive a closed browser. Some phones refuse storage in private mode.
const memory = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { value === null ? localStorage.removeItem(key) : localStorage.setItem(key, value); } catch { /* stay without it */ } }
};

async function api(path, body, method = body ? 'POST' : 'GET') {
  let response;
  try {
    response = await fetch(path, {method, cache: 'no-store', body: body && JSON.stringify(body),
      headers: body ? {'Content-Type': 'application/json'} : {}});
  } catch {
    throw Object.assign(new Error(t('No connection. Check the Wi-Fi and try again.')), {status: 0});
  }
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    const text = typeof result.detail === 'string' ? result.detail : 'Something went wrong. Try again.';
    throw Object.assign(new Error(t(text)), {status: response.status});
  }
  return result;
}
