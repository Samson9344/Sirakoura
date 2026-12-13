// Captures sources des vidéos Sirakoura.
// Usage : node capture.js <base_url> <dossier_sortie>
// Produit, pour chaque format (desktop 1920x1080 @2x, mobile 390 px @2.77x),
// des PNG d'états de l'app et un fichier rects.json (positions des éléments, en px CSS).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const BASE = process.argv[2] || 'http://localhost:9000';
const OUT = process.argv[3] || 'captures';
const EMAIL = process.env.SK_EMAIL || 'amina@exemple.test';
const PASS = process.env.SK_PASS || 'MotDePasse-Video-2026';

const FORMATS = {
  desktop: { viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 2 },
  mobile: { viewport: { width: 390, height: 693 }, deviceScaleFactor: 1080 / 390, isMobile: true, hasTouch: true },
};

async function rectsOf(page, sels) {
  return page.evaluate((sels) => {
    const out = {};
    for (const [k, s] of Object.entries(sels)) {
      const [css, txt] = s.split('|');
      out[k] = [...document.querySelectorAll(css)].filter((e) => !txt || e.innerText.includes(txt)).map((e) => {
        const r = e.getBoundingClientRect();
        return { x: r.x + scrollX, y: r.y + scrollY, w: r.width, h: r.height, text: e.innerText.trim().slice(0, 80) };
      });
    }
    out._page = { w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight, vw: innerWidth, vh: innerHeight };
    return out;
  }, sels);
}

(async () => {
  const browser = await chromium.launch();
  const rects = {};
  for (const [fmt, opts] of Object.entries(FORMATS)) {
    const dir = path.join(OUT, fmt);
    fs.mkdirSync(dir, { recursive: true });
    const ctx = await browser.newContext({ ...opts, locale: 'fr-FR', reducedMotion: 'reduce' });
    const page = await ctx.newPage();
    const shot = async (name, sels = {}) => {
      const full = true;
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(150);
      // Mobile : la barre de navigation fixe est capturée à part, puis masquée pour la capture pleine page
      // (sinon elle apparaîtrait au milieu de l'image) ; la composition la replace en bas de l'écran.
      if (fmt === 'mobile' && (await page.locator('nav.nav').count())) {
        await page.locator('nav.nav').first().screenshot({ path: path.join(dir, name + '-nav.png') });
        await page.evaluate(() => { document.querySelector('nav.nav').style.display = 'none'; });
      }
      await page.screenshot({ path: path.join(dir, name + '.png'), fullPage: full });
      if (fmt === 'mobile') await page.evaluate(() => { const n = document.querySelector('nav.nav'); if (n) n.style.display = ''; });
      rects[`${fmt}/${name}`] = await rectsOf(page, sels);
    };
    const calSels = {
      legend: '.legend__item',
      cand: '.chip.cat--application', exam: '.chip.cat--exam', res: '.chip.cat--results', insc: '.chip.cat--enrolment',
      chips: '.chip', grid: '.cal__grid', agenda: '.agenda', toggle: '.switch', perso: '.perso',
    };

    // S3/S4 : calendrier public
    await page.goto(BASE + '/');
    await shot('01-calendrier-public', calSels);

    // S5 : catalogue, filtre Ville = Casablanca
    await page.goto(BASE + '/catalogue/');
    const catSels = { filters: '.filters', ville: '#f-ville', submit: '.filters button[type=submit]', cards: '.opp-card', count: '[role=status]' };
    await shot('02-catalogue', catSels);
    const villeSel = page.locator('label:has-text("Ville") + select, select').filter({ has: page.locator('option:has-text("Casablanca")') }).first();
    await villeSel.selectOption({ label: 'Casablanca' });
    await villeSel.scrollIntoViewIfNeeded();
    await shot('03-catalogue-ville-choisie', catSels);
    await page.locator('.filters button[type=submit]').click();
    await page.waitForLoadState('networkidle');
    await page.evaluate(() => scrollTo(0, 0));
    await shot('04-catalogue-filtre', catSels);

    // S6 : fiche
    await page.goto(BASE + '/catalogue/');
    const ficheHref = await page.locator('a:has-text("génie civil")').first().getAttribute('href');
    await page.goto(BASE + ficheHref);
    const ficheSels = { sources: '.opp__layout aside .card, .card:has(.sources)', essentiel: '.facts', fields: '.card:has(.badge) ', echeances: '.timeline', badges: '.badge', cta: 'a.btn|site officiel', h1: 'h1' };

    await shot('05-fiche', ficheSels);

    // Connexion étudiant
    await page.goto(BASE + '/connexion/');
    await page.fill('input[type=email], input[name=username]', EMAIL);
    await page.fill('input[type=password]', PASS);
    await page.click('button[type=submit]');
    await page.waitForLoadState('networkidle');

    // S7 : préférences (remises à zéro avant capture)
    await page.goto(BASE + '/mon-espace/profil/?onglet=preferences');
    if (!(await page.locator('text=Enregistrer mes préférences').isVisible())) {
      const tab = page.locator('a:has-text("Préférences"), button:has-text("Préférences")').first();
      if (await tab.count()) { await tab.click(); await page.waitForLoadState('networkidle'); }
    }
    await page.evaluate(() => document.querySelectorAll('input[type=checkbox]:checked').forEach((c) => { c.checked = false; c.dispatchEvent(new Event('change', { bubbles: true })); }));
    const prefSels = { ing: 'label|Ingénierie', casa: 'form label|Casablanca', save: 'button|Enregistrer mes préférences', form: 'form|Enregistrer mes préférences' };
    await shot('06-preferences-avant', prefSels);
    await page.locator('label:has-text("Ingénierie")').first().click();
    await shot('07-preferences-ingenierie', prefSels);
    const casa = page.locator('form:has-text("Enregistrer mes préférences") label:has-text("Casablanca")').first();
    await casa.scrollIntoViewIfNeeded();
    await casa.click();
    await shot('08-preferences-casablanca', prefSels);
    await page.locator('button:has-text("Enregistrer mes préférences")').click();
    await page.waitForLoadState('networkidle');
    await shot('09-preferences-enregistrees', prefSels);

    // S7 : favori sur la fiche
    await page.goto(BASE + ficheHref);
    const favSels = { fav: '.save-btn', cta: 'a.btn|site officiel' };
    if ((await page.locator('.save-btn').innerText()).includes('Retirer')) { await page.click('.save-btn'); await page.waitForLoadState('networkidle'); }
    await shot('10-fiche-favori-avant', favSels);
    await page.click('.save-btn');
    await page.waitForLoadState('networkidle');
    await page.evaluate(() => scrollTo(0, 0));
    await shot('11-fiche-favori-apres', favSels);

    // S8 : calendrier connecté, personnalisation off puis on
    await page.goto(BASE + '/calendrier/');
    await shot('12-calendrier-normal', calSels);
    await page.goto(BASE + '/calendrier/?perso=1');
    await shot('13-calendrier-perso', { ...calSels, hi: '.chip--highlight', dim: '.chip--dim' });

    // Mon espace
    await page.goto(BASE + '/mon-espace/');
    await shot('14-mon-espace', {});
    await ctx.close();
  }
  fs.writeFileSync(path.join(OUT, 'rects.json'), JSON.stringify(rects, null, 1));
  await browser.close();
})();
