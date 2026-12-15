#!/usr/bin/env python3
# Instalador da Tab (IA embarcada) para o Termux do tablet.
# Uso:  python ~/storage/downloads/tab-instalar.py
import os, json, base64, shutil, subprocess, time, urllib.request
H=os.path.expanduser("~"); D=os.path.join(H,"tab-ia")
ARQ={"tab.py": "#!/usr/bin/env python3\n\"\"\"Tab — IA embarcada no tablet. Serve uma página de chat em 127.0.0.1:8787\ne repassa as mensagens ao 9router local (combo Engenheiro-IA).\"\"\"\nimport json, os, sys, urllib.request, urllib.error\nfrom http.server import ThreadingHTTPServer, BaseHTTPRequestHandler\n\nPORTA = int(os.environ.get(\"TAB_PORTA\", \"8787\"))\nROUTER = os.environ.get(\"TAB_ROUTER\", \"http://127.0.0.1:20128\").rstrip(\"/\")\nMODELO = os.environ.get(\"TAB_MODELO\", \"Engenheiro-IA\")\nPASTA = os.path.dirname(os.path.abspath(__file__))\nSISTEMA = (\"Você é a Tab, a IA embarcada no tablet Android do Carlos (ATCodifica). \"\n           \"Responda em português do Brasil, de forma direta e curta.\")\n\n\ndef chave():\n    if os.environ.get(\"TAB_CHAVE\"):\n        return os.environ[\"TAB_CHAVE\"]\n    arq = os.path.join(PASTA, \"chave\")\n    if os.path.exists(arq):\n        return open(arq).read().strip()\n    try:  # reaproveita a chave que o Claude Code do tablet já usa\n        env = json.load(open(os.path.expanduser(\"~/.claude/settings.json\"))).get(\"env\", {})\n        return env.get(\"ANTHROPIC_AUTH_TOKEN\") or env.get(\"ANTHROPIC_API_KEY\") or \"\"\n    except Exception:\n        return \"\"\n\n\ndef perguntar(mensagens):\n    corpo = json.dumps({\"model\": MODELO, \"stream\": False,\n                        \"messages\": [{\"role\": \"system\", \"content\": SISTEMA}] + mensagens[-30:]}).encode()\n    req = urllib.request.Request(ROUTER + \"/v1/chat/completions\", data=corpo, headers={\n        \"Content-Type\": \"application/json\", \"Authorization\": \"Bearer \" + chave()})\n    try:\n        with urllib.request.urlopen(req, timeout=180) as r:\n            dados = json.load(r)\n        return dados[\"choices\"][0][\"message\"][\"content\"], None\n    except urllib.error.HTTPError as e:\n        return None, f\"9router respondeu {e.code}: {e.read()[:300].decode('utf-8', 'replace')}\"\n    except urllib.error.URLError as e:\n        return None, f\"9router fora do ar em {ROUTER} ({e.reason})\"\n    except Exception as e:\n        return None, f\"erro: {e}\"\n\n\nclass H(BaseHTTPRequestHandler):\n    def log_message(self, *a):\n        pass\n\n    def enviar(self, cod, tipo, dados):\n        self.send_response(cod)\n        self.send_header(\"Content-Type\", tipo)\n        self.send_header(\"Content-Length\", str(len(dados)))\n        self.end_headers()\n        self.wfile.write(dados)\n\n    def do_GET(self):\n        if self.path == \"/saude\":\n            return self.enviar(200, \"text/plain\", b\"ok\")\n        self.enviar(200, \"text/html; charset=utf-8\", open(os.path.join(PASTA, \"index.html\"), \"rb\").read())\n\n    def do_POST(self):\n        if self.path != \"/api/chat\":\n            return self.enviar(404, \"text/plain\", b\"\")\n        try:\n            msgs = json.loads(self.rfile.read(int(self.headers.get(\"Content-Length\", 0))))[\"messages\"]\n        except Exception:\n            return self.enviar(400, \"application/json\", b'{\"erro\":\"pedido invalido\"}')\n        resp, erro = perguntar(msgs)\n        self.enviar(200, \"application/json\", json.dumps({\"resposta\": resp, \"erro\": erro}).encode())\n\n\nif __name__ == \"__main__\":\n    print(f\"Tab em http://127.0.0.1:{PORTA}  ->  {ROUTER} ({MODELO})\", flush=True)\n    ThreadingHTTPServer((\"127.0.0.1\", PORTA), H).serve_forever()\n", "index.html": "<!DOCTYPE html>\n<html lang=\"pt-BR\"><head><meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n<title>Tab</title>\n<style>\n:root{--bg:#0d1117;--c:#161b22;--l:#30363d;--t:#e6edf3;--m:#8b949e;--a:#2f81f7}\n*{box-sizing:border-box}html,body{height:100%;margin:0}\nbody{background:var(--bg);color:var(--t);font:16px system-ui,sans-serif;display:flex;flex-direction:column}\nheader{padding:12px 16px;border-bottom:1px solid var(--l);display:flex;align-items:center;gap:10px}\nheader b{font-size:20px}#st{color:var(--m);font-size:13px;margin-left:auto}\n#log{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px;max-width:900px;width:100%;margin:0 auto}\n.m{padding:10px 14px;border-radius:14px;max-width:85%;white-space:pre-wrap;line-height:1.45}\n.u{align-self:flex-end;background:var(--a)}.b{align-self:flex-start;background:var(--c);border:1px solid var(--l)}\n.e{align-self:center;color:#f85149;font-size:14px}\nform{display:flex;gap:8px;padding:12px;border-top:1px solid var(--l);max-width:900px;width:100%;margin:0 auto}\ntextarea{flex:1;resize:none;background:var(--c);color:var(--t);border:1px solid var(--l);border-radius:12px;padding:10px;font:inherit;height:48px}\nbutton{background:var(--a);color:#fff;border:0;border-radius:12px;padding:0 18px;font:inherit}\nbutton[disabled]{opacity:.5}#limpar{background:transparent;color:var(--m);border:1px solid var(--l);padding:4px 10px;font-size:13px}\n</style></head><body>\n<header><b>Tab</b><span style=\"color:var(--m)\">IA embarcada</span><span id=\"st\"></span><button id=\"limpar\">Limpar</button></header>\n<div id=\"log\"></div>\n<form id=\"f\"><textarea id=\"q\" placeholder=\"Fale com a Tab…\"></textarea><button id=\"ir\">Enviar</button></form>\n<script>\nlet hist=[];try{hist=JSON.parse(localStorage.getItem('tab-hist')||'[]')}catch(e){}\nconst log=document.getElementById('log'),q=document.getElementById('q'),ir=document.getElementById('ir'),st=document.getElementById('st');\nfunction add(c,t){const d=document.createElement('div');d.className='m '+c;d.textContent=t;log.appendChild(d);log.scrollTop=log.scrollHeight}\nfunction salvar(){try{localStorage.setItem('tab-hist',JSON.stringify(hist.slice(-60)))}catch(e){}}\nhist.forEach(m=>add(m.role==='user'?'u':'b',m.content));\ndocument.getElementById('limpar').onclick=()=>{hist=[];salvar();log.innerHTML=''};\nq.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();document.getElementById('f').requestSubmit()}});\ndocument.getElementById('f').onsubmit=async e=>{\n  e.preventDefault();const t=q.value.trim();if(!t)return;\n  q.value='';add('u',t);hist.push({role:'user',content:t});ir.disabled=true;st.textContent='pensando…';\n  try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages:hist})});\n    const j=await r.json();\n    if(j.erro){hist.pop();add('e',j.erro)}else{hist.push({role:'assistant',content:j.resposta});add('b',j.resposta)}\n  }catch(err){hist.pop();add('e','A Tab não respondeu. Toque no ícone Tab para religar.')}\n  salvar();ir.disabled=false;st.textContent='';q.focus()};\n</script></body></html>\n", "iniciar.sh": "#!/data/data/com.termux/files/usr/bin/bash\n# Liga o 9router (se preciso) e depois a Tab. Pode rodar quantas vezes quiser.\nD=\"$HOME/tab-ia\"\nporta_ok(){ (exec 3<>/dev/tcp/127.0.0.1/$1) 2>/dev/null; }\ntermux-wake-lock 2>/dev/null\n\n# 1) 9router primeiro\nif ! porta_ok 20128; then\n  echo \"Ligando o 9router...\"\n  if [ -f \"$HOME/start-9router.sh\" ]; then\n    bash \"$HOME/start-9router.sh\" >/dev/null 2>&1\n  else\n    nohup 9router -n -l --skip-update -p 20128 -H 127.0.0.1 >\"$D/9router.log\" 2>&1 &\n  fi\n  for i in $(seq 1 60); do porta_ok 20128 && break; sleep 1; done\nfi\nif ! porta_ok 20128; then echo \"ERRO: o 9router não subiu em 127.0.0.1:20128\"; exit 1; fi\n\n# 2) Tab, só depois do 9router\nif ! porta_ok 8787; then\n  echo \"Ligando a Tab...\"\n  nohup python \"$D/tab.py\" >\"$D/tab.log\" 2>&1 &\n  for i in $(seq 1 15); do porta_ok 8787 && break; sleep 1; done\nfi\nporta_ok 8787 && echo \"Tab no ar: http://127.0.0.1:8787\" || { echo \"ERRO: a Tab não subiu (veja $D/tab.log)\"; exit 1; }\n"}
ICONE='iVBORw0KGgoAAAANSUhEUgAAAMAAAADACAYAAABS3GwHAAAFj0lEQVR42u3dP46cRRCG8f5KK+GQhBNwAYdIhMQcgJSMhCM4cEpI7gwRcQAOYAky34EDQGiklYYDoPXM7nT3V931e0J7Za1n36er+u+2BgAAAAAAgP05fATjuFwul24/qOPwsyLA3iEnBwGEnRQEEHoyEEDgCUEAwScCAYSeDAQQfCIQYLHQv377sdu/9eHNKzIQIGfwewY9oxg7i3AI/jphP1uKHUU4BH+P0M+UYScRDuHfL/QzZNhFgkPw9w79aBlWF+GoHv5KoR8lw8oSHIKPyiIc1cIv+GNFWE2CQ/BRWYRj9/AL/nkirCDBsWv4BT+HCNklOIz6qFwNDqM+KleDEH7MqrIZj6Efq4df8NerBpkqQQg/ZleDTJUghB+VJThWC7/g79USnd0OhfDjzGpwdiUI4UdlCUL4UVmCEH5UliCEH5UlCOFHZQlC+FFZgtjhjAn2PkO0vAC32iz8JJhdBUL4UVmCQ/hxC59/9d3//uyfP35ts45NjDoycboAwr9e8HuLcIsEowQIb/DjnvA/5+sy5im0PugR6nskOHM+EJbDUHl5NPT96DWa39sK3ZKL3lUg9P1ohZ/BD60PKrdCofXBihL0qgKh9UHlVii0PmidNrZ67AzPzktofVC5FQofM3qM5j1H/2UmwUZ/EowO/+gq8ODHjFvCPeo0aFv1ZTijP1qy1+ZecmK0TAX4/uuH9uM3Ct41fvr9sf3y52OZ/29Y9kQrvEMcNr7QCm+MhdEflavAg9EfbdH7xE/l8zmT4TD6Y2Twn7oj8Km/m5kvO8HY/j5xNwG0P8h2n/jenIb2B5Unw2H0xw73iV+aV3MAlCa0P6jcBqkAUAH0/2hFj0aE9gdt0fvEPXJX5nzwu/eP7d37Ocd8f/vhs/blF/0eM/7r70v79ud/2XVGC6T9wcr3ia/lN7Q/WPk+8b35c0UKpe8TEwBpJ8Ylf00qkEYAE2C0zfcDwgQYrfCxCC0QtEAAAQACAAQACHBtCdQKENpCK0FP5VkFgAoAEAAgAEAAgAAAAQACAAQACAAQACAAQACAAAABAAIABAAIACwvwLVfN//hzSufHtJwLY9P5VkFgAoAEAAgAEAAgAA9Zt5AS7AC9GIBri2FAivwqRxrgaAFAggAEMBEGHUmwDcJYCKMXSfAWiBogTKUIeCs3EWPMgKs2P5ogaAFylSOgNl5UwGgApgHoGL/370CaIOwUvvzbAFUAew0+psDwBwgc3kCRucrRpYXIHP7M6wFUgWwSq5ihmVAxtF/6CRYFcAKebIKhGYVaFC5UQUwa/R/aVuuAkAFUAVQcfRXAVCeLsuZl8vlcu1rXr/96NNGqtF/agXQCiFjXuKsDQggQ+5i5jejCiBL63PaJJgEyJSPyFaSgJk5izO+OVUAZ7c+p+8DkAAZ8hBnligS4Dk5GNFixwp9GjAqT1G19KF26zNFAK0QsrY+0yoACZA1/NNaIBIgY/hTHocmgfBv+Vsin2MzCYR/1ipiZF3KIoHwb/l7gkkg/Jn2jyL7pgYJhH/LSTAJhD/DyYFYZXubBMK/5TIoCYR/+Vch2qSXJZpXJrZa489wYDJWPe2nGgj/djvBJBD+si3QPe2QlmidYw3Z7onELpcfVAPh36YC3FMJVIOch9my3hBc4tqilsioX1oA1cCoX16AeyQgwvyz+6s8irDkyw1EEPzSAtwrARHGrKSt+BTO8m/3EEHwSwvQQ4KKMvTaN1n9AbStXm/rJcKuMvTcLNzl5b/tni/sKcEOMozYId/p2ctt3+8cIcIqMow6FrLje6/bP2A7SoQsUsw4A7XzQ8dlXnCeIcJIMc447Ffhhe+ST5ifIUP1Z8gJQATBJwAZhJ4ARBB8AhBC4AlABqEnACmEnQDkEHIAAAAAADCS/wCOyh00WyQ1pgAAAABJRU5ErkJggg=='
BASH="#!/data/data/com.termux/files/usr/bin/bash\n"

def escreve(caminho, conteudo, exe=False):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    modo = "wb" if isinstance(conteudo, bytes) else "w"
    with open(caminho, modo, **({} if modo=="wb" else {"encoding":"utf-8"})) as f: f.write(conteudo)
    if exe: os.chmod(caminho, 0o755)

print("== 1. Procurando o que já existe da Tab ==")
achados=[]
for raiz, dirs, nomes in os.walk(H):
    if raiz.count(os.sep)-H.count(os.sep) >= 4: dirs[:]=[]; continue
    dirs[:] = [d for d in dirs if d not in ("node_modules",".git",".npm",".cache","storage","tab-ia") and not d.startswith("tab-ia.bak")]
    for n in dirs+nomes:
        b=n.lower()
        if "tab" in b and not any(x in b for x in ("table","stable","tabs.")):
            achados.append(os.path.join(raiz,n))
print("\n".join(achados[:40]) or "(nada com 'tab' no nome)")

if os.path.isdir(D):
    bk=D+".bak-"+time.strftime("%Y%m%d-%H%M%S"); shutil.copytree(D,bk); print("backup da versão anterior:",bk)
os.makedirs(D, exist_ok=True)
escreve(os.path.join(D,"encontrado-antes.txt"), "\n".join(achados)+"\n")

print("== 2. Instalando a Tab em ~/tab-ia ==")
escreve(os.path.join(D,"tab.py"), ARQ["tab.py"], exe=True)
escreve(os.path.join(D,"index.html"), ARQ["index.html"])
escreve(os.path.join(D,"iniciar.sh"), ARQ["iniciar.sh"], exe=True)

print("== 3. Ícone 'Tab' (Termux:Widget) ==")
escreve(os.path.join(H,".shortcuts","Tab"), BASH+'bash "$HOME/tab-ia/iniciar.sh" && termux-open-url http://127.0.0.1:8787\n', exe=True)
escreve(os.path.join(H,".shortcuts","icons","Tab.png"), base64.b64decode(ICONE))

print("== 4. Início automático (Termux:Boot e ao abrir o Termux) ==")
escreve(os.path.join(H,".termux","boot","start-tab"), BASH+'sleep 5\nbash "$HOME/tab-ia/iniciar.sh" >"$HOME/tab-ia/boot.log" 2>&1\n', exe=True)
rc=os.path.join(H,".bashrc")
atual=open(rc,encoding="utf-8").read() if os.path.exists(rc) else ""
if "tab-ia/iniciar.sh" not in atual:
    if atual: shutil.copy(rc, rc+".antes-tab")
    with open(rc,"a",encoding="utf-8") as f: f.write('\nbash "$HOME/tab-ia/iniciar.sh" >/dev/null 2>&1 &  # Tab\n')

print("== 5. Ligando 9router + Tab e testando ==")
subprocess.call(["bash", os.path.join(D,"iniciar.sh")])
try:
    req=urllib.request.Request("http://127.0.0.1:8787/api/chat",
        data=json.dumps({"messages":[{"role":"user","content":"Responda só: Tab ok"}]}).encode(),
        headers={"Content-Type":"application/json"})
    r=json.load(urllib.request.urlopen(req, timeout=180))
    print("TESTE:", r.get("resposta") or ("FALHOU - "+str(r.get("erro"))))
except Exception as e:
    print("TESTE FALHOU:", e)

print("""
PRONTO. Falta só no Android (uma vez):
 - Instale pelo F-Droid os apps Termux:Widget e Termux:Boot (mesma origem do seu Termux).
 - Abra o Termux:Boot uma vez.
 - Na tela inicial: segure o dedo > Widgets > Termux:Widget > escolha 'Tab'.
""")
