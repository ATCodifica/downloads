#!/usr/bin/env node
// Mede cada modelo do combo Engenheiro-IA no 9router local e põe os mais rápidos na frente.
// Uso:  node ~/tab-velocidade.js            (mede e reordena)
//       node ~/tab-velocidade.js --so-medir (só mostra os tempos)
//       node ~/tab-velocidade.js --desfazer (volta à ordem anterior)
//       node ~/tab-velocidade.js --combo Tab-Rapida   (mede outro combo)
const fs = require("fs"), path = require("path"), os = require("os"), { execSync } = require("child_process");

const iC = process.argv.indexOf("--combo");
const COMBO = iC > 0 ? process.argv[iC + 1] : (process.env.TAB_MODELO || "Engenheiro-IA");
const ROUTER = (process.env.TAB_ROUTER || "http://127.0.0.1:20128").replace(/\/$/, "");
const LIMITE = 45000; // ms por modelo
const BACKUP = path.join(os.homedir(), "tab-ia", COMBO === "Engenheiro-IA" ? "combo-antes-velocidade.json" : `combo-antes-velocidade-${COMBO}.json`);

function apiDo9router() {
  const raiz = execSync("npm root -g").toString().trim();
  return require(path.join(raiz, "9router", "src", "cli", "api", "client.js"));
}

function chave() {
  if (process.env.TAB_CHAVE) return process.env.TAB_CHAVE;
  try { return fs.readFileSync(path.join(os.homedir(), "tab-ia", "chave"), "utf8").trim(); } catch {}
  try {
    const env = JSON.parse(fs.readFileSync(path.join(os.homedir(), ".claude", "settings.json"), "utf8")).env || {};
    return env.ANTHROPIC_AUTH_TOKEN || env.ANTHROPIC_API_KEY || "";
  } catch { return ""; }
}

const nome = (m) => typeof m === "string" ? m : (m.id || m.name || `${m.provider}/${m.model}`);

async function medir(modelo) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), LIMITE);
  const ini = Date.now();
  try {
    const r = await fetch(ROUTER + "/v1/chat/completions", {
      method: "POST", signal: ctl.signal,
      headers: { "Content-Type": "application/json", Authorization: "Bearer " + chave() },
      body: JSON.stringify({ model: modelo, stream: true, max_tokens: 30,
        messages: [{ role: "user", content: "Responda só: ok" }] }),
    });
    if (!r.ok) return { ok: false, erro: "HTTP " + r.status };
    const leitor = r.body.getReader(), dec = new TextDecoder();
    let buf = "", primeiro = null;
    for (;;) {
      const { value, done } = await leitor.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      if (primeiro === null && /"content"\s*:\s*"[^"]/.test(buf)) primeiro = Date.now() - ini;
      if (/"error"/.test(buf) && primeiro === null) return { ok: false, erro: buf.slice(0, 120) };
    }
    if (primeiro === null) {
      if (/"content"\s*:\s*"[^"]/.test(buf)) primeiro = Date.now() - ini;
      else return { ok: false, erro: "sem texto" };
    }
    return { ok: true, ms: primeiro, total: Date.now() - ini };
  } catch (e) {
    return { ok: false, erro: e.name === "AbortError" ? `passou de ${LIMITE / 1000}s` : String(e.message || e) };
  } finally { clearTimeout(t); }
}

(async () => {
  const api = apiDo9router();
  const lista = await api.getCombos();
  if (!lista.success) { console.log("Não consegui ler os combos do 9router:", lista.error); process.exit(1); }
  const combos = lista.data.combos || lista.data || [];
  const combo = combos.find((c) => c.name === COMBO);
  if (!combo) { console.log(`Combo "${COMBO}" não existe. Combos: ${combos.map((c) => c.name).join(", ")}`); process.exit(1); }

  if (process.argv.includes("--desfazer")) {
    const antes = JSON.parse(fs.readFileSync(BACKUP, "utf8"));
    const r = await api.updateCombo(combo.id, { name: combo.name, models: antes });
    console.log(r.success ? "Ordem anterior restaurada." : "Falhou: " + r.error);
    return;
  }

  const modelos = combo.models || [];
  console.log(`Medindo ${modelos.length} modelos do ${COMBO} (tempo até a primeira palavra)...\n`);
  const res = [];
  for (const m of modelos) {
    const n = nome(m);
    process.stdout.write(n.padEnd(48).slice(0, 48));
    const r = await medir(n);
    console.log(r.ok ? `${(r.ms / 1000).toFixed(1)} s` : `FALHOU (${r.erro})`);
    res.push({ m, n, ...r });
  }

  const bons = res.filter((r) => r.ok).sort((a, b) => a.ms - b.ms);
  const ruins = res.filter((r) => !r.ok);
  console.log(`\nFuncionando: ${bons.length}   Falhando: ${ruins.length}`);
  if (!bons.length) { console.log("Nenhum modelo respondeu. Não mexi no combo."); return; }
  console.log("Nova ordem: " + bons.map((r) => r.n).join(" → ") + (ruins.length ? "  (os que falharam vão para o fim)" : ""));
  if (process.argv.includes("--so-medir")) return;

  fs.mkdirSync(path.dirname(BACKUP), { recursive: true });
  fs.writeFileSync(BACKUP, JSON.stringify(modelos, null, 1));
  const nova = [...bons, ...ruins].map((r) => r.m);
  const r = await api.updateCombo(combo.id, { name: combo.name, models: nova });
  console.log(r.success ? `\nCombo ${COMBO} reordenado. Para voltar: node ~/tab-velocidade.js --desfazer`
                        : "\nNão consegui salvar: " + r.error);
})();
