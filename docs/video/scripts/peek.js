const { chromium } = require('playwright');
(async()=>{
 const b=await chromium.launch(); const base='http://localhost:9000';
 for (const [name,vp] of [['d',{width:1920,height:1080}],['m',{width:390,height:844}]]){
  const c=await b.newContext({viewport:vp, deviceScaleFactor:1}); const p=await c.newPage();
  for (const u of ['/','/catalogue/']) {await p.goto(base+u); await p.screenshot({path:`shots/peek-${name}${u.replace(/\//g,'_')}.png`});}
  await p.goto(base+'/connexion/'); await p.screenshot({path:`shots/peek-${name}-login.png`});
  await p.fill('input[name=username], input[type=email]','amina@exemple.test'); await p.fill('input[type=password]','MotDePasse-Video-2026'); await p.click('button[type=submit]'); await p.waitForLoadState();
  console.log(p.url());
  for (const u of ['/mon-espace/','/calendrier/']) {await p.goto(base+u); await p.screenshot({path:`shots/peek-${name}${u.replace(/\//g,'_')}.png`});}
  await c.close();}
 await b.close();})();
