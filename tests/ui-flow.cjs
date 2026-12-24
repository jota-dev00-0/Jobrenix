// Execute com Node e Playwright disponíveis, a partir da raiz do projeto.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function flow(browser, width) {
  const page = await browser.newPage({viewport:{width, height:780}});
  page.setDefaultTimeout(3500);
  const errors = [];
  page.on("pageerror", error => errors.push(error));
  const jobs = ["A", "B"].map(id => ({id, title:"Cargo " + id, origin_phrase:"Empresa · publicada no Portal", source:"jooble", source_url:"https://example.org"}));
  const profile = {id:"secret", contact:{full_name:"Ana"}, skills:["Python"]};
  let valid = false;
  let unavailable = false;
  let release;
  const slow = new Promise(resolve => { release = resolve; });
  await page.route("**/*", async route => {
    const request = route.request();
    const {pathname, search} = new URL(request.url());
    const reply = json => route.fulfill({json});
    switch (pathname) {
      case "/": return route.fulfill({path:"ui/index.html"});
      case "/api/profiles/import":
        assert.match(request.headers()["content-type"], /multipart/);
        return reply({profile, persisted:true});
      case "/api/profiles/secret/confirm": return reply({profile:{...profile, confirmed:true}});
      case "/api/jobs/list": return reply({jobs:[]});
      case "/api/jobs/discover": return reply({jobs, total_found:2, total_persisted:2,
        sources:[{source:"jooble", status:"skipped", configured:false}]});
      case "/api/jobs/analyze":
        if (search.endsWith("A")) await slow;
        if (unavailable) return reply({analysis:{available:false,message:"análise indisponível",
          required_skills:[],responsibilities:[],nice_to_have:[]}});
        return reply({analysis:{required_skills:[search.endsWith("A") ? "Antiga" : "Python"]}});
      case "/api/drafts/generate":
        assert.equal(request.postDataJSON().job_id, "B");
        return reply({draft_id:"secret", draft:{content:{full_name:"Perfil aprovado",email:"demo@example.org",soft_skills:["Comunicação"],summary:"Resumo profissional"}},
          validation:{ok:valid, issues:valid ? [] : ["missing_evidence_ref:secret"]}});
      case "/api/applications/approve": return reply({draft_id:"secret"});
      case "/api/exports/secret/preview": return route.fulfill({body:"Currículo aprovado"});
      default:
        if (pathname.startsWith("/ui/")) return route.fulfill({path:pathname.slice(1)});
        return route.abort();
    }
  });
  await page.goto("http://localhost/#perfil");
  const file = {name:"cv.pdf", mimeType:"application/pdf", buffer:Buffer.from("test")};
  if (width === 390) {
    await page.evaluate(() => {
      const dataTransfer = new DataTransfer();
      dataTransfer.items.add(new File(["test"], "cv.docx"));
      document.querySelector("#drop").dispatchEvent(new DragEvent("drop", {dataTransfer}));
    });
  } else await page.setInputFiles("#file", file);
  await page.click("#confirm");
  await page.click("#next");
  await page.fill("input[name=role]", "Python");
  await page.click("#search");
  await page.waitForSelector("#jobs button[aria-pressed=true]");
  assert.match(await page.innerText("#jobs"), /publicada no Portal/);
  await page.locator("#jobs button").last().press("Enter");
  await page.waitForSelector("#analysis li");
  release();
  await page.click("#detail a[href='#rascunho']");
  await page.click("#generate");
  await page.waitForSelector("#checks li");
  assert.match(await page.innerText("#resume"), /Perfil aprovado[\s\S]*demo@example.org[\s\S]*Comunicação/);
  assert(await page.isDisabled("#approve"));
  assert.doesNotMatch(await page.innerText("body"), /secret|[{}\[\]]/);
  valid = true;
  await page.click("#generate");
  await page.click("#approve");
  await page.waitForSelector("#preview iframe[src^=blob]");
  await page.selectOption("#format","md");
  await page.waitForSelector("#preview pre");
  assert.match(await page.getAttribute("#download","href"), /download\?fmt=md/);
  await page.goBack();
  await page.waitForSelector("#view-rascunho");
  await page.evaluate(() => window.scrollTo(0,document.body.scrollHeight));
  assert.equal((await page.locator("nav").boundingBox()).y, 0);
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.click("nav a[href='#vagas']");
  assert.match(await page.innerText("#analysis"), /Python/);
  assert.match(await page.innerText("#sources"), /não configurada/);
  unavailable = true;
  await page.locator("#jobs button").last().click();
  await page.getByText("análise indisponível", {exact:true}).waitFor();
  assert.match(await page.innerText("#analysis"), /Responsabilidades[\s\S]*Não informado/);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROME_PATH});
  try {
    for (const width of [390,1280]) await flow(browser, width);
  } finally { await browser.close(); }
})();
