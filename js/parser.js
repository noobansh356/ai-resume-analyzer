// Turns an uploaded resume file into plain text, entirely in the browser.
// PDF -> PDF.js (global pdfjsLib), DOCX -> Mammoth.js (global mammoth), TXT -> read directly.

export const SUPPORTED = ['pdf', 'docx', 'txt'];
export const MAX_BYTES = 5 * 1024 * 1024; // 5 MB
export const MIN_WORDS = 100; // below this we assume a scanned / image-only file

export const extensionOf = (file) => (file.name.split('.').pop() || '').toLowerCase();

/** Throws an Error with a user-friendly message if the file can't be used. */
export function validateFile(file) {
  if (!SUPPORTED.includes(extensionOf(file)))
    throw new Error("That file type isn't supported. Use a PDF, DOCX or TXT file.");
  if (file.size > MAX_BYTES) throw new Error('That file is over 5 MB. Try a smaller export of your resume.');
}

/** Returns { text, pages, words, ext }. */
export async function extractText(file) {
  const ext = extensionOf(file);
  let text = '';
  let pages = 1;

  if (ext === 'pdf') {
    ({ text, pages } = await readPdf(file));
  } else if (ext === 'docx') {
    if (!window.mammoth) throw new Error('DOCX reader did not load');
    text = (await mammoth.extractRawText({ arrayBuffer: await file.arrayBuffer() })).value;
  } else {
    text = await file.text();
  }

  text = text
    .replace(/[ \t]+/g, ' ')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
  return { text, pages, words: countWords(text), ext };
}

export const countWords = (text) => (text.trim() ? text.trim().split(/\s+/).length : 0);

async function readPdf(file) {
  if (!window.pdfjsLib) throw new Error('PDF reader did not load');
  // pdf.worker.min.js is loaded as a normal script, so PDF.js runs in the main thread
  const pdf = await pdfjsLib.getDocument({ data: await file.arrayBuffer() }).promise;
  let text = '';

  for (let i = 1; i <= pdf.numPages; i++) {
    const content = await (await pdf.getPage(i)).getTextContent();
    // PDF.js returns text in fragments; start a new line whenever the vertical position changes
    let line = '';
    let lastY = null;
    for (const item of content.items) {
      const y = item.transform[5];
      if (lastY !== null && Math.abs(y - lastY) > 2) {
        text += line.trim() + '\n';
        line = '';
      }
      line += item.str + (item.hasEOL ? '\n' : ' ');
      lastY = y;
    }
    text += line.trim() + '\n\n';
  }
  return { text, pages: pdf.numPages };
}
