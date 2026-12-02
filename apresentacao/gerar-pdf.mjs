// Gera apresentacao.pdf a partir do deck. Uso: numa pasta temporaria, `npm i playwright-core`; depois
// `PW_DIR=/pasta/temporaria node gerar-pdf.mjs [saida.pdf]` (padrao: apresentacao.pdf ao lado deste arquivo).
// Requer /usr/bin/chromium e python3 com PIL. Rode `./copiar-diagramas.sh` e `gerar-equacoes.py` antes.
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const { chromium } = createRequire(process.env.PW_DIR ? resolve(process.env.PW_DIR) + '/' : import.meta.url)('playwright-core');
const saida = resolve(process.argv[2] || join(aqui, 'apresentacao.pdf'));
const url = pathToFileURL(join(aqui, 'index.html')).href;
const html = readFileSync(join(aqui, 'index.html'), 'utf8');

// passos e trocas de diagrama vem do proprio HTML: data-steps de cada slide; data-hide-at = passo em que
// o diagrama anterior some, entao o estado anterior a troca e hide-at - 1.
const caps = [];
for (const m of html.matchAll(/<section class="slide[^"]*" id="s(\d+)" data-steps="(\d+)">([\s\S]*?)<\/section>/g)) {
  const [n, passos] = [+m[1], +m[2]];
  for (const h of m[3].matchAll(/data-hide-at="(\d+)"/g)) caps.push([n, +h[1] - 1]);
  caps.push([n, passos]);
}
console.log('capturas:', caps.map(([n, s]) => `${n}/${s}`).join(' '));

const tmp = mkdtempSync(join(tmpdir(), 'deck-pdf-'));
const browser = await chromium.launch({ executablePath: '/usr/bin/chromium' });
try {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  let i = 0;
  for (const [n, s] of caps) {
    await page.goto('about:blank'); // forca recarga: so o hash muda entre capturas
    await page.goto(`${url}#${n}/${s}`);
    await page.waitForTimeout(2500);
    await page.screenshot({ path: join(tmp, String(i++).padStart(3, '0') + '.png') });
  }
  execFileSync('python3', ['-c', [
    'import sys, glob',
    'from PIL import Image',
    'ims = [Image.open(f).convert("RGB") for f in sorted(glob.glob(sys.argv[1] + "/*.png"))]',
    'ims[0].save(sys.argv[2], save_all=True, append_images=ims[1:], resolution=96)',
  ].join('\n'), tmp, saida]);
  console.log(`${caps.length} paginas -> ${saida}`);
} finally {
  await browser.close();
  rmSync(tmp, { recursive: true, force: true });
}
