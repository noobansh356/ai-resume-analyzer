// Entry point: wires the form, upload box and buttons to the other modules.

import { $, showMsg, copy, reduceMotion } from './utils.js';
import { initScene, setSpeed, setTone } from './scene.js';
import { initTilt } from './tilt.js';
import { validateFile, extractText, countWords, MIN_WORDS } from './parser.js';
import { SAMPLE_RESUME, SAMPLE_JD, SAMPLE_ROLE } from './sample-data.js';
import { analyzeResume, errorMessage, getHealth } from './ai.js';
import { renderReport } from './render.js';

const state = { text: '', fileName: '', reportText: '' };

initScene($('scene'));
initTilt();
checkEngine();

/* ---------- engine status: is the backend up, is the local LLM ready? ---------- */
async function checkEngine() {
  const el = $('engineStatus');
  const health = await getHealth();
  if (!health) {
    el.className = 'engine off';
    el.textContent = ['localhost', '127.0.0.1'].includes(location.hostname)
      ? 'Analysis server offline. Run: cd backend && uv run uvicorn app.main:app'
      : 'Analysis server is waking up (free hosting sleeps when idle). Retrying…';
    setTimeout(checkEngine, 8000); // keep checking until it answers
    return;
  }
  const llm = health.llm || {};
  if (llm.model_ready) {
    el.className = 'engine ok';
    el.textContent = `Engine online · NLP + local LLM (${llm.model})`;
  } else if (llm.disabled) {
    // public demo: rule-based rewrites only (run the project locally for LLM rewrites)
    el.className = 'engine ok';
    el.textContent = 'Engine online · NLP analysis + rule-based rewrites';
    $('llmRow').classList.add('hide');
    $('useLlm').checked = false;
  } else {
    el.className = 'engine part';
    el.textContent = llm.running
      ? `Engine online · LLM model not downloaded (ollama pull ${llm.model}); using template rewrites`
      : 'Engine online · Ollama not running; using template rewrites';
    $('useLlm').checked = false;
  }
}

/* ---------- upload ---------- */
const drop = $('drop');
const fileInput = $('fileIn');

drop.addEventListener('click', () => fileInput.click());
drop.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' || e.key === ' ') {
    e.preventDefault();
    fileInput.click();
  }
});
['dragenter', 'dragover'].forEach((ev) =>
  drop.addEventListener(ev, (e) => {
    e.preventDefault();
    drop.classList.add('over');
  }),
);
['dragleave', 'drop'].forEach((ev) =>
  drop.addEventListener(ev, (e) => {
    e.preventDefault();
    drop.classList.remove('over');
  }),
);
drop.addEventListener('drop', (e) => e.dataTransfer.files[0] && handleFile(e.dataTransfer.files[0]));
fileInput.addEventListener('change', () => fileInput.files[0] && handleFile(fileInput.files[0]));

function showFileCard(ext, name, meta) {
  $('fExt').textContent = ext.toUpperCase();
  $('fName').textContent = name;
  $('fMeta').textContent = meta;
  $('dzEmpty').classList.add('hide');
  $('fileBox').classList.add('on');
}

async function handleFile(file) {
  showMsg('fMsg');
  try {
    validateFile(file);
  } catch (err) {
    return showMsg('fMsg', err.message);
  }

  drop.classList.add('busy');
  try {
    const { text, pages, words, ext } = await extractText(file);
    state.text = text;
    state.fileName = file.name;
    $('resumeText').value = text;

    const pageInfo = ext === 'pdf' ? `${pages} ${pages === 1 ? 'page' : 'pages'} · ` : '';
    showFileCard(ext, file.name, `${pageInfo}${words.toLocaleString()} words extracted`);

    if (words < MIN_WORDS) {
      showMsg(
        'fMsg',
        `We could only read ${words} words. If this is a scanned PDF, paste your resume text below instead.`,
      );
      $('pasteBox').classList.add('on');
    }
  } catch {
    showMsg('fMsg', "We couldn't read that file. Paste your resume text below instead.");
    $('pasteBox').classList.add('on');
  } finally {
    drop.classList.remove('busy');
  }
}

$('togglePaste').addEventListener('click', () => {
  $('pasteBox').classList.toggle('on');
  $('resumeText').focus();
});
$('resumeText').addEventListener('input', (e) => (state.text = e.target.value));

const updateJdCount = () => ($('jdCount').textContent = `${$('jd').value.length.toLocaleString()} / 15,000`);
$('jd').addEventListener('input', updateJdCount);

/* ---------- sample ---------- */
$('sample').addEventListener('click', () => {
  state.text = SAMPLE_RESUME;
  state.fileName = 'Sample resume (fictional)';
  $('resumeText').value = SAMPLE_RESUME;
  $('pasteBox').classList.add('on');
  $('jd').value = SAMPLE_JD;
  $('role').value = SAMPLE_ROLE;
  updateJdCount();
  showFileCard('txt', 'Sample resume (fictional person)', `${countWords(SAMPLE_RESUME)} words · sample data`);
  showMsg('fMsg');
});

/* ---------- progress steps while the backend works ---------- */
let stepTimer;
function setProgress(on) {
  $('prog').classList.toggle('on', on);
  drop.classList.toggle('busy', on);
  setSpeed(on ? 4 : 1); // the 3D core spins faster while analyzing

  const steps = [...document.querySelectorAll('.step')];
  clearInterval(stepTimer);
  steps.forEach((s) => (s.className = 'step'));
  if (!on) return;

  let i = 0;
  steps[0].classList.add('act');
  stepTimer = setInterval(() => {
    if (i < steps.length - 1) {
      steps[i].className = 'step done';
      steps[++i].classList.add('act');
    }
  }, 2500);
}

/* ---------- analyze ---------- */
$('form').addEventListener('submit', async (e) => {
  e.preventDefault();
  showMsg('aiMsg');

  const resume = ($('resumeText').value || state.text).trim();
  if (countWords(resume) < 40) {
    return showMsg('aiMsg', 'Add your resume first: upload a file or paste at least a few lines of text.');
  }
  const jd = $('jd').value;
  const role = $('role').value.trim();

  $('go').disabled = true;
  setProgress(true);
  try {
    const report = await analyzeResume({ resume, jd, role, useLlm: $('useLlm').checked });
    state.reportText = renderReport(report, { hasJD: !!jd.trim(), fileName: state.fileName });
  } catch (err) {
    showMsg('aiMsg', errorMessage(err));
  } finally {
    $('go').disabled = false;
    setProgress(false);
  }
});

/* ---------- report buttons ---------- */
$('copyAll').addEventListener('click', () => copy(state.reportText));

$('again').addEventListener('click', () => {
  $('form').reset();
  Object.assign(state, { text: '', fileName: '', reportText: '' });
  fileInput.value = '';
  $('dzEmpty').classList.remove('hide');
  $('fileBox').classList.remove('on');
  $('pasteBox').classList.remove('on');
  $('report').classList.remove('on');
  showMsg('fMsg');
  showMsg('aiMsg');
  updateJdCount();
  setTone('#3cf2ff');
  scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
});
