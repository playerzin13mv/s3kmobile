#!/usr/bin/env python3
"""Extrator de Data.rsdk (RSDKvB, formato do RSDKv4/Sonic 2 2013).
Uso: python rsdk_extract.py Data.rsdk [pasta_saida] [names.txt]
Os arquivos ficam com o nome real quando o nome esta no names.txt; senao vao
para _desconhecidos/ com o hash no nome (extensao detectada pelo conteudo)."""
import sys, os, struct, hashlib, csv

def guess_ext(b):
    if b[:4] == b"GIF8": return "gif"
    if b[:4] == b"\x89PNG": return "png"
    if b[:4] == b"OggS": return "ogg"
    if b[:4] == b"RIFF": return "wav"
    if b[:2] == b"BM": return "bmp"
    head = b[:200]
    if head and all(c in (9, 10, 13) or 32 <= c < 127 for c in head): return "txt"
    return "bin"

def main():
    if len(sys.argv) < 2:
        print(__doc__); return 1
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(src)[0] + "_extraido"
    namesf = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "names.txt")
    data = open(src, "rb").read()
    if data[:6] != b"RSDKvB":
        print("Nao parece um Data.rsdk do RSDKv4 (assinatura RSDKvB nao encontrada)."); return 1
    count = struct.unpack_from("<H", data, 6)[0]
    pos = 8
    entries = []
    for _ in range(count):
        h = data[pos:pos + 16]
        off, size = struct.unpack_from("<II", data, pos + 16)
        pos += 24
        entries.append((h, off, size & 0x7FFFFFFF, bool(size & 0x80000000)))
    print("Arquivos no pacote:", count)

    names = {"data/game/gameconfig.bin", "bytecode/globalcode.bin"}
    if os.path.exists(namesf):
        for l in open(namesf, encoding="utf-8", errors="ignore"):
            l = l.strip()
            if l and "%" not in l and not l.startswith("#"): names.add(l)
    names = sorted(names)

    def variants(n):
        d = hashlib.md5(n.lower().encode()).digest()
        return d, b"".join(d[i * 4:i * 4 + 4][::-1] for i in range(4))
    hashes = {e[0] for e in entries}
    mode = None
    for n in ("Data/Game/GameConfig.bin", "Bytecode/GlobalCode.bin"):
        a, b = variants(n)
        if a in hashes: mode = 0; break
        if b in hashes: mode = 1; break
    if mode is None:
        print("AVISO: nao consegui casar nenhum nome conhecido; tudo vai como desconhecido.")
    else:
        print("Formato do hash reconhecido (modo %d)." % mode)
    lookup = {}
    if mode is not None:
        for n in names: lookup[variants(n)[mode]] = n

    rows = []; named = unk = encc = 0
    for h, off, size, enc in entries:
        chunk = data[off:off + size]
        name = lookup.get(h)
        if enc:
            rel = os.path.join("_criptografados", h.hex() + ".bin"); encc += 1
        elif name:
            rel = name; named += 1
        else:
            rel = os.path.join("_desconhecidos", h.hex() + "." + guess_ext(chunk)); unk += 1
        dest = os.path.join(out, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        open(dest, "wb").write(chunk)
        rows.append([h.hex(), name or "", rel, off, size, int(enc)])
    with open(os.path.join(out, "indice.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["hash", "nome", "arquivo", "offset", "tamanho", "criptografado"]); w.writerows(rows)
    print("Com nome: %d | Desconhecidos: %d | Criptografados: %d" % (named, unk, encc))
    print("Saida em:", out)
    return 0

if __name__ == "__main__":
    sys.exit(main())
