"""Exporta los productos de la tienda StockStore (artifact) a un CSV de Shopify.

Uso:  python3 exportar_productos.py tienda.html ../
Genera ../productos.csv y ../imagenes/*.webp|jpg|png
Las fotos se referencian por URL pública de GitHub (repo público) para que
Shopify las descargue al importar.
"""
import base64, csv, hashlib, html, json, os, re, sys, unicodedata

REPO_RAW = "https://raw.githubusercontent.com/moreyrabautista77-netizen/bauti-mochila/{branch}/stockstore-shopify/imagenes/{name}"
BRANCH = os.environ.get("RAMA", "main")

src, out = sys.argv[1], sys.argv[2]
h = open(src, encoding="utf8").read()
data = json.loads(re.search(r'<script type="application/json" id="tienda-data">(.*?)</script>', h, re.S).group(1))
cats = {c["id"]: c["nombre"] for c in data["categorias"]}
imgdir = os.path.join(out, "imagenes")
os.makedirs(imgdir, exist_ok=True)

def slug(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60] or "producto"

def body(desc):
    paras = [p.strip() for p in re.split(r"\n\s*\n", desc.strip()) if p.strip()]
    res = []
    for p in paras:
        t = html.escape(p)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        res.append("<p>" + t.replace("\n", "<br>") + "</p>")
    return "".join(res)

def save(datauri, base):
    m = re.match(r"data:image/(\w+);base64,(.*)", datauri, re.S)
    ext = {"jpeg": "jpg"}.get(m.group(1), m.group(1))
    raw = base64.b64decode(m.group(2))
    name = f"{base}.{ext}"
    open(os.path.join(imgdir, name), "wb").write(raw)
    return name, hashlib.sha1(raw).hexdigest()

def cap(s):
    return s.strip().capitalize()

# logo
if data["tienda"].get("logo"):
    save(data["tienda"]["logo"], "logo-stockstore")

COLS = ["Handle", "Title", "Body (HTML)", "Vendor", "Type", "Tags", "Published",
        "Option1 Name", "Option1 Value", "Option2 Name", "Option2 Value",
        "Variant SKU", "Variant Grams", "Variant Inventory Tracker", "Variant Inventory Qty",
        "Variant Inventory Policy", "Variant Fulfillment Service", "Variant Price",
        "Variant Compare At Price", "Variant Requires Shipping", "Variant Taxable",
        "Image Src", "Image Position", "Image Alt Text", "Status"]
rows, seen_handles, notas = [], set(), []

for p in data["productos"]:
    if p.get("visible") is False:
        continue
    title = p["nombre"].strip()
    if title.startswith('"') and title.endswith('"'):
        title = title[1:-1]
    title = re.sub(r"[\s–-]+$", "", title).strip()
    handle = slug(title)
    while handle in seen_handles:
        handle += "-2"
    seen_handles.add(handle)

    tags = []
    for e in p.get("escalas") or []:
        tags.append(f"escala:{e['cant']}:{int(e['total'])}")
    if p.get("grupoEscala"):
        tags.append("grupo:" + p["grupoEscala"].strip().lower())
    if p.get("aPedido"):
        tags.append("a-pedido")
    tags.append(cats.get(p["categoria"], ""))

    talles = [t for t in p.get("talles") or []]
    colores = [cap(c) for c in p.get("colores") or []]
    # Un solo par de zapatillas con un talle fijo en el título: no tiene sentido ofrecer 36 a 44.
    if p["categoria"] == "categoria-jxcu" and len(talles) > 1:
        notas.append(f"{title}: tenía talles 36–44 cargados pero el título dice un talle y hay stock 1; se exporta sin selector de talle.")
        talles = []
    opts = []
    if talles: opts.append(("Talle", talles))
    if colores and len(colores) > 1 or (colores and talles): opts.append(("Color", colores))
    combos = [()]
    for _, vals in opts:
        combos = [c + (v,) for c in combos for v in vals]

    stock = int(p.get("stock") or 0)
    a_pedido = bool(p.get("aPedido"))
    per = stock if len(combos) == 1 else max(stock // len(combos), 0)

    imgs, hashes = [], set()
    srcs = [p.get("imagen")] + list(p.get("imagenes") or [])
    if p.get("fotoUso"):
        srcs.insert(1, p["fotoUso"])
    for i, s in enumerate(x for x in srcs if x):
        name, hsh = save(s, f"{handle}-{len(imgs)+1}")
        if hsh in hashes:
            os.remove(os.path.join(imgdir, name)); continue
        hashes.add(hsh)
        imgs.append(name)

    n = max(len(combos), len(imgs))
    for i in range(n):
        r = dict.fromkeys(COLS, "")
        r["Handle"] = handle
        if i == 0:
            r.update({"Title": title, "Body (HTML)": body(p.get("descripcion", "")), "Vendor": "StockStore",
                      "Type": cats.get(p["categoria"], ""), "Tags": ", ".join(t for t in tags if t),
                      "Published": "TRUE", "Status": "active"})
            r["Option1 Name"] = opts[0][0] if opts else "Title"
            if len(opts) > 1: r["Option2 Name"] = opts[1][0]
        if i < len(combos):
            c = combos[i]
            r["Option1 Value"] = c[0] if c else "Default Title"
            if len(c) > 1: r["Option2 Value"] = c[1]
            r.update({"Variant SKU": f"{p['id']}{'-' + '-'.join(slug(x) for x in c) if c else ''}",
                      "Variant Grams": "0", "Variant Inventory Tracker": "shopify",
                      "Variant Inventory Qty": "0" if a_pedido else str(per),
                      "Variant Inventory Policy": "continue" if a_pedido else "deny",
                      "Variant Fulfillment Service": "manual", "Variant Price": str(int(p["precio"])),
                      "Variant Compare At Price": str(int(p["precioAnterior"])) if p.get("precioAnterior", 0) > p["precio"] else "",
                      "Variant Requires Shipping": "TRUE", "Variant Taxable": "FALSE"})
        if i < len(imgs):
            r["Image Src"] = REPO_RAW.format(branch=BRANCH, name=imgs[i])
            r["Image Position"] = str(i + 1)
            r["Image Alt Text"] = title
        rows.append(r)

with open(os.path.join(out, "productos.csv"), "w", newline="", encoding="utf8") as f:
    w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
print(len(seen_handles), "productos,", len(rows), "filas")
for n in notas: print("NOTA:", n)
