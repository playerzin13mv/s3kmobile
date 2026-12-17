#!/usr/bin/env python3
"""Patch do S3KMobile: launcher, permissoes, nome do app e pasta S3KMobile no motor."""
import os, re, sys
import xml.etree.ElementTree as ET

ENGINE = sys.argv[1] if len(sys.argv) > 1 else "engine"
HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(ENGINE, "android", "app", "src", "main")
MANIFEST = os.path.join(MAIN, "AndroidManifest.xml")
NS = "http://schemas.android.com/apk/res/android"
ET.register_namespace("android", NS)
ET.register_namespace("tools", "http://schemas.android.com/tools")
A = lambda n: "{%s}%s" % (NS, n)
def rep(*a): print("S3KPATCH", *a, flush=True)

# ---------- 1) Manifest ----------
tree = ET.parse(MANIFEST)
root = tree.getroot()
pkg = root.get("package")
if not pkg:
    for g in ("app/build.gradle", "app/build.gradle.kts"):
        p = os.path.join(ENGINE, "android", g)
        if os.path.exists(p):
            m = re.search(r'(?:namespace|applicationId)\s*=?\s*["\']([\w.]+)["\']', open(p).read())
            if m: pkg = m.group(1); break
rep("pacote:", pkg)
app = root.find("application")

orig = None
for act in app.findall("activity"):
    for f in act.findall("intent-filter"):
        acts = [a.get(A("name")) for a in f.findall("action")]
        cats = [c.get(A("name")) for c in f.findall("category")]
        if "android.intent.action.MAIN" in acts and "android.intent.category.LAUNCHER" in cats:
            orig = act
            act.remove(f)
            break
    if orig is not None: break
if orig is None:
    rep("ERRO: activity principal nao encontrada. Manifest:")
    print(open(MANIFEST).read())
    sys.exit(1)

nxt = orig.get(A("name"))
if nxt.startswith("."): nxt = (pkg or "") + nxt
elif "." not in nxt: nxt = (pkg or "") + "." + nxt
rep("activity original do jogo:", nxt)
orig.set(A("exported"), "false")

new = ET.SubElement(app, "activity")
new.set(A("name"), "com.s3kmobile.launcher.S3KLauncherActivity")
new.set(A("exported"), "true")
new.set(A("label"), "S3KMOBILE")
for k in ("theme", "screenOrientation"):
    if orig.get(A(k)): new.set(A(k), orig.get(A(k)))
f = ET.SubElement(new, "intent-filter")
ET.SubElement(f, "action", {A("name"): "android.intent.action.MAIN"})
ET.SubElement(f, "category", {A("name"): "android.intent.category.LAUNCHER"})

app.set(A("label"), "S3KMOBILE")
app.set(A("requestLegacyExternalStorage"), "true")
have = {p.get(A("name")) for p in root.findall("uses-permission")}
for i, perm in enumerate(["android.permission.MANAGE_EXTERNAL_STORAGE",
             "android.permission.READ_EXTERNAL_STORAGE",
             "android.permission.WRITE_EXTERNAL_STORAGE"]):
    if perm not in have:
        e = ET.Element("uses-permission"); e.set(A("name"), perm)
        root.insert(i, e)
tree.write(MANIFEST, encoding="utf-8", xml_declaration=True)
rep("manifest atualizado")

# ---------- 2) Launcher Java ----------
jdir = os.path.join(MAIN, "java", "com", "s3kmobile", "launcher")
os.makedirs(jdir, exist_ok=True)
src = open(os.path.join(HERE, "S3KLauncherActivity.java"), encoding="utf-8").read()
open(os.path.join(jdir, "S3KLauncherActivity.java"), "w", encoding="utf-8").write(
    src.replace("__NEXT_ACTIVITY__", nxt))
rep("launcher criado em", jdir)

# ---------- 3) Pasta de dados do motor ----------
TARGET = '"/storage/emulated/0/S3KMobile"'
pat = re.compile(r"SDL_AndroidGetExternalStoragePath\s*\(\s*\)")
hints = re.compile(r"getExternalFilesDir|Android/data|AndroidGetExternal|AndroidGetInternal|getFilesDir|/storage|BASE_PATH")
changed = 0; shown = 0
for dp, dns, fns in os.walk(ENGINE):
    dns[:] = [d for d in dns if d not in (".git", "dependencies", "SDL", "build", ".cxx", "gradle")]
    for fn in fns:
        if not fn.endswith((".cpp", ".hpp", ".c", ".h", ".mm", ".java")): continue
        p = os.path.join(dp, fn)
        try: txt = open(p, encoding="utf-8", errors="ignore").read()
        except Exception: continue
        for ln, line in enumerate(txt.splitlines(), 1):
            if hints.search(line) and shown < 60:
                rep("dica", os.path.relpath(p, ENGINE) + ":" + str(ln), line.strip()[:160]); shown += 1
        new_txt, n = pat.subn(TARGET, txt)
        if n:
            open(p, "w", encoding="utf-8").write(new_txt)
            changed += n
            rep("pasta trocada em", os.path.relpath(p, ENGINE), n, "ocorrencia(s)")
rep("total de trocas de pasta:", changed)
if changed == 0:
    rep("AVISO: o motor nao usa SDL_AndroidGetExternalStoragePath; veja as dicas acima")

# ---------- 4) BASE_PATH (e aqui que o motor define a pasta dos arquivos) ----------
BASE = '"/storage/emulated/0/S3KMobile/"'
bp = re.compile(r'(#\s*define\s+BASE_PATH\s+)""')
hp = os.path.join(ENGINE, "RSDKv4", "RetroEngine.hpp")
if os.path.exists(hp):
    t = open(hp, encoding="utf-8", errors="ignore").read()
    t2, n = bp.subn(lambda m: m.group(1) + BASE, t)
    if n:
        open(hp, "w", encoding="utf-8").write(t2)
        rep("BASE_PATH trocado em RetroEngine.hpp:", n, "ocorrencia(s) ->", BASE)
    else:
        rep("ERRO: nao achei '#define BASE_PATH \"\"' em RetroEngine.hpp")
        sys.exit(1)
else:
    rep("ERRO: RetroEngine.hpp nao encontrado em", hp)
    sys.exit(1)

# ---------- 5) Despeja trechos do codigo do motor no log (pra diagnostico) ----------
def dump(path, start, count, title):
    try:
        lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()
    except Exception:
        return
    rel = os.path.relpath(path, ENGINE)
    print("S3KSRC ===== %s (%s, linha %d) =====" % (title, rel, start + 1), flush=True)
    for i in range(start, min(start + count, len(lines))):
        print("S3KSRC %d: %s" % (i + 1, lines[i]), flush=True)

targets = [
    (re.compile(r"\bint\s+main\s*\(|SDL_main"), 90, "main"),
    (re.compile(r"RetroEngine::Init\s*\("), 110, "RetroEngine::Init"),
    (re.compile(r"\bInitUserdata\s*\(\s*\)\s*\{?\s*$"), 110, "InitUserdata"),
    (re.compile(r"\bWriteSettings\s*\(\s*\)\s*\{?\s*$"), 25, "WriteSettings"),
]
rs = os.path.join(ENGINE, "RSDKv4")
done = set()
for fn in sorted(os.listdir(rs)) if os.path.isdir(rs) else []:
    if not fn.endswith((".cpp", ".hpp")): continue
    p = os.path.join(rs, fn)
    try: ls = open(p, encoding="utf-8", errors="ignore").read().splitlines()
    except Exception: continue
    for idx, line in enumerate(ls):
        for rx, cnt, title in targets:
            if title in done: continue
            if rx.search(line) and not line.strip().startswith("//") and ";" not in line.split("//")[0]:
                dump(p, idx, cnt, title)
                done.add(title)
rep("trechos do motor despejados:", sorted(done))

# ---------- 6) No Android o motor pega a pasta via Java: getBasePath() ----------
NEWPATH = "/storage/emulated/0/S3KMobile/"
rx_m = re.compile(r"(?:public\s+|protected\s+|private\s+)?String\s+getBasePath\s*\(\s*\)\s*\{")
patched = False
jroot = os.path.join(ENGINE, "android", "app", "src")
for dp, dns, fns in os.walk(jroot):
    for fn in fns:
        if not fn.endswith(".java"): continue
        p = os.path.join(dp, fn)
        t = open(p, encoding="utf-8", errors="ignore").read()
        m = rx_m.search(t)
        if not m: continue
        i = m.end(); depth = 1
        while i < len(t) and depth:
            if t[i] == "{": depth += 1
            elif t[i] == "}": depth -= 1
            i += 1
        rep("getBasePath original em", os.path.relpath(p, ENGINE) + ":")
        for l in t[m.start():i].splitlines(): print("S3KSRC " + l, flush=True)
        body = ('public String getBasePath() {\n'
                '        try { new java.io.File("%s").mkdirs(); } catch (Throwable ignored) { }\n'
                '        return "%s";\n    }') % (NEWPATH.rstrip("/"), NEWPATH)
        t = t[:m.start()] + body + t[i:]
        open(p, "w", encoding="utf-8").write(t)
        rep("getBasePath() agora retorna", NEWPATH)
        patched = True
if not patched:
    rep("ERRO: getBasePath() nao encontrado nos .java")
    sys.exit(1)

# ---------- 7) Diagnostico v0.6: leitor do Data.rsdk e objetos nativos (menu) ----------
rd = os.path.join(ENGINE, "RSDKv4", "Reader.cpp")
if os.path.exists(rd):
    dump(rd, 415, 230, "Reader.cpp parte 2 (descriptografia)")
no = os.path.join(ENGINE, "RSDKv4", "NativeObjects")
if os.path.isdir(no):
    print("S3KSRC ===== NativeObjects (arquivos) =====", flush=True)
    for fn in sorted(os.listdir(no)):
        print("S3KSRC %s %d bytes" % (fn, os.path.getsize(os.path.join(no, fn))), flush=True)
rep("diagnostico v0.6 concluido")

# ---------- 8) Diagnostico v0.7: nomes de arquivos usados no codigo + mod loader ----------
strrx = re.compile(r'"((?:Data|Bytecode|Stages|Scripts)/[^"\\]*)"')
names = set()
modctx = []
for dp, dns, fns in os.walk(os.path.join(ENGINE, "RSDKv4")):
    for fn in fns:
        if not fn.endswith((".cpp", ".hpp")): continue
        pth = os.path.join(dp, fn)
        try: ls = open(pth, encoding="utf-8", errors="ignore").read().splitlines()
        except Exception: continue
        for idx, line in enumerate(ls):
            for m in strrx.finditer(line):
                names.add(m.group(1))
            if "mod.ini" in line and len(modctx) < 3:
                modctx.append((pth, idx))
print("S3KSRC ===== NOMES (strings Data/ Bytecode/ Stages/ no codigo) =====", flush=True)
for n in sorted(names):
    print("S3KSRC NOME " + n, flush=True)
for pth, idx in modctx:
    dump(pth, max(0, idx - 6), 70, "mod.ini")
rep("diagnostico v0.7 concluido:", len(names), "nomes")

# ---------- 9) Dev Menu: nome do jogo e versao do app ----------
dbg = os.path.join(ENGINE, "RSDKv4", "Debug.cpp")
t = open(dbg, encoding="utf-8", errors="ignore").read()
rx_v = re.compile(r'StrCopy\(version, Engine\.gameWindowText\);\s*StrAdd\(version, " Version"\);')
t, n1 = rx_v.subn('StrCopy(version, "Sonic 3 & Knuckles");', t)
t, n2 = re.subn(r'AddTextMenuEntry\(&gameMenu\[0\], Engine\.gameVersion\);', 'AddTextMenuEntry(&gameMenu[0], "v0.15");', t)
if n1 and n2:
    open(dbg, "w", encoding="utf-8").write(t)
    rep("Dev Menu atualizado:", n1, n2)
else:
    rep("AVISO: texto do Dev Menu nao encontrado", n1, n2)

# ---------- 10) Espelho do Maven Central (evita erro 429 no build) ----------
idir = os.path.expanduser("~/.gradle/init.d")
os.makedirs(idir, exist_ok=True)
MIRROR = "maven { url 'https://maven-central.storage-download.googleapis.com/maven2/' }"
with open(os.path.join(idir, "espelho.gradle"), "w") as f:
    f.write("allprojects {\n  buildscript { repositories { google(); %s } }\n  repositories { google(); %s }\n}\n" % (MIRROR, MIRROR))
rep("espelho do Maven configurado")

# ---------- 11) Blue Spheres: so o Special Stage usa script em texto (as fases ficam no codigo original) ----------
scn = os.path.join(ENGINE, "RSDKv4", "Scene.cpp")
t = open(scn, encoding="utf-8", errors="ignore").read()
marca = "StrAdd(scriptPath, stageList[activeStageList][stageListPosition].folder);"
velho = "if (bytecodeExists && !forceUseScripts) {"
novo = """bool s3kText = false;
#if RETRO_USE_MOD_LOADER
            if (activeStageList == STAGELIST_SPECIAL) {
                for (int m = 0; m < (int)modList.size(); ++m)
                    if (modList[m].active && modList[m].fileMap.count("data/scripts/special/specialsetup.txt"))
                        s3kText = true;
            }
#endif
            if (bytecodeExists && !forceUseScripts && !s3kText) {"""
ini = t.find(marca)
pos = t.find(velho, ini)
if ini < 0 or pos < 0 or pos - ini > 700:
    rep("ERRO: nao achei o carregamento dos scripts da fase em Scene.cpp"); sys.exit(1)
open(scn, "w", encoding="utf-8").write(t[:pos] + novo + t[pos + len(velho):])
rep("Blue Spheres: Special Stage em texto ativado")
