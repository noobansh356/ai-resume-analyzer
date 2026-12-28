// Draws the report: score gauge, sub-score bars, skill chips, strengths/weaknesses,
// rewrites, ATS checks and next actions. All AI text goes through esc() — never raw HTML.

import { $, esc, copy, reduceMotion } from './utils.js';
import { clamp, overallScore, bandOf, toneOf } from './scoring.js';
import { setTone } from './scene.js';

const GAUGE_LENGTH = 527.8; // circumference of the gauge circle (2 × π × 84)

export function renderReport(data, { hasJD, fileName }) {
  const subs = data.sub_scores.map((s) => ({ ...s, score: clamp(s.score) }));
  const overall = data.overall_score ?? overallScore(subs);
  const colour = toneOf(overall);

  $('report').classList.add('on');
  $('rTitle').textContent = hasJD ? 'Match against this job' : 'General resume review';
  const engine = data.engine
    ? ` · analyzed in ${(data.engine.ms / 1000).toFixed(1)}s · rewrites: ${data.engine.rewrites}`
    : '';
  $('rSub').textContent = (fileName ? 'Resume: ' + fileName : 'Resume: pasted text') + engine;
  $('summary').textContent = data.summary || '';

  renderGauge(overall, colour, hasJD, data.candidate || {});
  renderBars(subs);
  renderSkills(data.skills || {});
  $('strengths').innerHTML = cardList(data.strengths);
  $('weaknesses').innerHTML = cardList(data.weaknesses);
  renderRewrites(data.rewrites || []);
  renderAts(data.ats_checks || []);
  $('actions').innerHTML = (data.next_actions || []).map((a) => `<li><span>${esc(a)}</span></li>`).join('');

  setTone(colour); // the 3D core takes the score's colour
  $('report').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth' });

  return toPlainText(data, subs, overall);
}

function renderGauge(overall, colour, hasJD, candidate) {
  const arc = $('arc');
  arc.setAttribute('stroke', colour);
  arc.style.strokeDashoffset = GAUGE_LENGTH;
  // two frames so the browser registers the start position before animating
  requestAnimationFrame(() =>
    requestAnimationFrame(() => (arc.style.strokeDashoffset = GAUGE_LENGTH * (1 - overall / 100))),
  );

  // count the number up with an ease-out curve
  if (reduceMotion) {
    $('gnum').textContent = overall;
  } else {
    const start = performance.now();
    const tick = (now) => {
      const p = Math.min(1, (now - start) / 1600);
      $('gnum').textContent = Math.round(overall * (1 - (1 - p) ** 3));
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  $('band').textContent = (hasJD ? '' : 'Quality: ') + bandOf(overall);
  $('band').style.color = colour;
  $('cand').textContent = [
    candidate.name,
    candidate.headline,
    candidate.years_experience ? candidate.years_experience + ' yrs experience' : '',
  ]
    .filter(Boolean)
    .join(' · ');
}

function renderBars(subs) {
  $('bars').innerHTML = subs
    .map(
      (s) => `<div class="bar">
        <div class="t">${esc(s.name)}<span>${s.score}</span></div>
        <div class="track"><div class="fill" data-w="${s.score}" style="background:${toneOf(s.score)};box-shadow:0 0 12px ${toneOf(s.score)}"></div></div>
        <p>${esc(s.note)}</p>
      </div>`,
    )
    .join('');
  // fill the bars one after another
  setTimeout(
    () =>
      document
        .querySelectorAll('.fill')
        .forEach((f, i) => setTimeout(() => (f.style.width = f.dataset.w + '%'), i * 150)),
    80,
  );
}

function renderSkills(skills) {
  const chips = (id, list, cls) => {
    const items = (list || []).filter(Boolean);
    $(id).innerHTML = items.length
      ? items.map((k, i) => `<span class="chip ${cls}" style="animation-delay:${i * 45}ms">${esc(k)}</span>`).join('')
      : '<span class="note">None found</span>';
    return items.length;
  };
  $('mN').textContent = chips('matched', skills.matched, 'ok');
  $('xN').textContent = chips('missing', skills.missing, 'no');
  $('bN').textContent = chips('bonus', skills.bonus, 'bn');
}

const cardList = (items) =>
  (items || []).map((x) => `<li><b>${esc(x.title)}</b><span>${esc(x.detail)}</span></li>`).join('');

function renderRewrites(rewrites) {
  $('rewrites').innerHTML = rewrites
    .map(
      (r, i) => `<div class="rwc">
        <div><div class="k">Original</div><div class="o">${esc(r.original)}</div></div>
        <div><div class="k">Improved</div><div class="n">${esc(r.improved)}</div></div>
        <button type="button" class="cp" data-i="${i}">Copy</button>
        <p class="w">${esc(r.why)}</p>
      </div>`,
    )
    .join('');
  $('rewrites')
    .querySelectorAll('.cp')
    .forEach((btn) => btn.addEventListener('click', () => copy(rewrites[btn.dataset.i].improved)));
}

function renderAts(checks) {
  $('ats').innerHTML = checks
    .map((a) => {
      const status = ['pass', 'warn', 'fail'].includes(a.status) ? a.status : 'warn';
      return `<div class="at"><i class="${status}">${status.toUpperCase()}</i><div>${esc(a.check)}<span>${esc(a.detail)}</span></div></div>`;
    })
    .join('');
}

/** Plain-text version of the report for the "Copy full report" button. */
function toPlainText(d, subs, overall) {
  const s = d.skills || {};
  return [
    `RESUME ANALYSIS — ${bandOf(overall)} (${overall}/100)`,
    d.summary || '',
    '',
    'SCORES',
    ...subs.map((x) => `- ${x.name}: ${x.score} — ${x.note || ''}`),
    '',
    'MATCHED SKILLS: ' + (s.matched || []).join(', '),
    'MISSING: ' + (s.missing || []).join(', '),
    'BONUS: ' + (s.bonus || []).join(', '),
    '',
    'STRENGTHS',
    ...(d.strengths || []).map((x) => `- ${x.title}: ${x.detail}`),
    '',
    'WEAKNESSES',
    ...(d.weaknesses || []).map((x) => `- ${x.title}: ${x.detail}`),
    '',
    'REWRITES',
    ...(d.rewrites || []).map((r) => `- Before: ${r.original}\n  After: ${r.improved}\n  Why: ${r.why}`),
    '',
    'ATS CHECKS',
    ...(d.ats_checks || []).map((a) => `- [${a.status}] ${a.check}: ${a.detail}`),
    '',
    'NEXT ACTIONS',
    ...(d.next_actions || []).map((a, i) => `${i + 1}. ${a}`),
  ].join('\n');
}
