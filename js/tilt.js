// Tilts glass panels (.tilt) slightly towards the mouse for a 3D feel.

import { reduceMotion } from './utils.js';

export function initTilt() {
  // only on devices with a mouse, and never when reduced motion is on
  if (reduceMotion || !matchMedia('(pointer: fine)').matches) return;

  document.querySelectorAll('.tilt').forEach((el) => {
    el.addEventListener('pointermove', (e) => {
      const box = el.getBoundingClientRect();
      const x = (e.clientX - box.left) / box.width - 0.5;
      const y = (e.clientY - box.top) / box.height - 0.5;
      el.style.transform = `perspective(1100px) rotateY(${x * 5}deg) rotateX(${-y * 5}deg)`;
    });
    el.addEventListener('pointerleave', () => (el.style.transform = ''));
  });
}
