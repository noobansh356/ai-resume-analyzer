// Small DOM helpers shared by every module.

/** Shorthand for document.getElementById. */
export const $ = (id) => document.getElementById(id);

/** Escape text before it is placed inside an HTML string (blocks injected markup). */
export const esc = (s) =>
  String(s ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );

/** True when the user has asked the OS to reduce motion. */
export const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

/** Show or hide an inline message element. Pass no text to hide it. */
export function showMsg(id, text) {
  $(id).textContent = text || '';
  $(id).classList.toggle('on', !!text);
}

let toastTimer;
/** Brief confirmation pill at the bottom of the screen. */
export function toast(text) {
  const el = $('toast');
  el.textContent = text;
  el.classList.add('on');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('on'), 1600);
}

/** Copy text to the clipboard and confirm with a toast. */
export async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
    toast('Copied');
  } catch {
    toast('Copy was blocked by the browser');
  }
}
