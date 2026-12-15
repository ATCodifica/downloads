#!/usr/bin/env node
// Cria o combo "Tab-Rapida" (só da Tab) com a ordem rápida atual do Engenheiro-IA,
// devolve o Engenheiro-IA à ordem anterior (backup do tab-velocidade.js) e liga a Tab ao combo novo.
const fs = require("fs"), path = require("path"), os = require("os"), { execSync } = require("child_process");

const NOVO = "Tab-Rapida", BASE = "Engenheiro-IA";
const DIR = path.join(os.homedir(), "tab-ia");
const BACKUP = path.join(DIR, "combo-antes-velocidade.json");
const api = require(path.join(execSync("npm root -g").toString().trim(), "9router", "src", "cli", "api", "client.js"));

(async () => {
  const lista = await api.getCombos();
  if (!lista.success) { console.log("Não consegui ler os combos:", lista.error); process.exit(1); }
  const combos = lista.data.combos || lista.data || [];
  const base = combos.find((c) => c.name === BASE);
  if (!base) { console.log(`Combo ${BASE} não existe.`); process.exit(1); }
  const rapida = [...(base.models || [])];

  // 1) combo da Tab
  const existe = combos.find((c) => c.name === NOVO);
  const r1 = existe ? await api.updateCombo(existe.id, { name: NOVO, models: rapida })
                    : await api.createCombo({ name: NOVO, models: rapida });
  if (!r1.success) { console.log(`Não consegui criar o ${NOVO}:`, r1.error); process.exit(1); }
  console.log(`${NOVO}: ${rapida.map((m) => typeof m === "string" ? m : m.id || m.name).join(" → ")}`);

  // 2) Engenheiro-IA volta à ordem anterior
  if (fs.existsSync(BACKUP)) {
    const antes = JSON.parse(fs.readFileSync(BACKUP, "utf8"));
    const r2 = await api.updateCombo(base.id, { name: BASE, models: antes });
    console.log(r2.success ? `${BASE}: ordem anterior restaurada (Claude Code do tablet como antes).`
                           : `Não consegui restaurar o ${BASE}: ${r2.error}`);
  } else console.log(`Sem backup da ordem antiga do ${BASE}; deixei como está.`);

  // 3) Tab passa a usar o combo novo
  fs.mkdirSync(DIR, { recursive: true });
  fs.writeFileSync(path.join(DIR, "modelo"), NOVO + "\n");
  console.log(`Tab ligada ao ${NOVO} (arquivo ~/tab-ia/modelo).`);
})();
