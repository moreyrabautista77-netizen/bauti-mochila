"""Stockstore: control financiero en UNA sola hoja.
Izquierda (A:S): libro de movimientos (Venta / Compra stock / Gasto / Sueldo).
Derecha (U:AF): productos y stock, vendedores, resultado mensual, consulta rápida, guía.
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule, CellIsRule
from openpyxl.chart import BarChart, Reference
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter as L, column_index_from_string as CI
import sys

OUT = sys.argv[1]
F = "Arial"
DARK, ACC = "1F2937", "0F766E"
INPUT = Font(name=F, color="0000FF", size=10)
CALC = Font(name=F, color="000000", size=10)
YELLOW = PatternFill("solid", fgColor="FFF59D")
CALC_FILL = PatternFill("solid", fgColor="EEF2F7")
SOFT = PatternFill("solid", fgColor="F3F4F6")
thin = Side(style="thin", color="D1D5DB")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
MONEY = '"$"#,##0;-"$"#,##0;"-"'
PCT = '0%;-0%;"-"'
DATE = "dd/mm/yyyy"
def fill(c): return PatternFill("solid", fgColor=c)

wb = Workbook()
ws = wb.active
ws.title = "Stockstore"
ws.sheet_view.showGridLines = False
ws.sheet_view.zoomScale = 90

def hdr(cell, text, color=DARK, size=9):
    c = ws[cell]
    c.value = text
    c.font = Font(name=F, bold=True, color="FFFFFF", size=size)
    c.fill = fill(color)
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    c.border = BOX

def inp(cell, value=None, fmt=None, yellow=True):
    c = ws[cell]
    if value is not None:
        c.value = value
    c.font = Font(name=F, color="0000FF", bold=True, size=10)
    if yellow:
        c.fill = YELLOW
    c.border = BOX
    c.alignment = Alignment(horizontal="center")
    if fmt:
        c.number_format = fmt

def label(cell, text, size=9, bold=True, color="374151", italic=False):
    c = ws[cell]
    c.value = text
    c.font = Font(name=F, size=size, bold=bold, color=color, italic=italic)

def section(cell, text):
    c = ws[cell]
    c.value = text
    c.font = Font(name=F, size=13, bold=True, color=DARK)

# ------------------------------------------------------------------ layout
R1, R2 = 6, 1005            # filas de movimientos
H = 5                        # fila de encabezados
cols = [  # (letra, título, ancho, tipo)
    ("A", "Fecha", 11, "in"),
    ("B", "Tipo", 13, "in"),
    ("C", "Producto", 30, "in"),
    ("D", "Cant.", 6, "in"),
    ("E", "Cliente / Proveedor / Persona", 22, "in"),
    ("F", "Quién vendió", 13, "in"),
    ("G", "Medio de pago", 14, "in"),
    ("H", "Estado", 10, "in"),
    ("I", "Precio especial (opcional)", 11, "in"),
    ("J", "Desc. manual (opcional)", 9, "in"),
    ("K", "Monto gasto / sueldo", 12, "in"),
    ("L", "Precio unit.", 11, "f"),
    ("M", "Desc.", 7, "f"),
    ("N", "Ingreso", 12, "f"),
    ("O", "Egreso", 12, "f"),
    ("P", "Costo mercadería", 12, "f"),
    ("Q", "Comisión vendedor", 11, "f"),
    ("R", "Ganancia", 12, "f"),
    ("S", "Notas", 24, "in"),
]
for col, t, w, k in cols:
    ws.column_dimensions[col].width = w
    hdr(f"{col}{H}", t, DARK if k == "in" else ACC)
ws.row_dimensions[H].height = 36
ws.column_dimensions["T"].width = 3

# Panel derecho: columnas U..AF
right_w = {"U": 30, "V": 11, "W": 11, "X": 9, "Y": 10, "Z": 10, "AA": 10, "AB": 9, "AC": 9, "AD": 9, "AE": 11, "AF": 9, "AG": 12}
for c, w in right_w.items():
    ws.column_dimensions[c].width = w

# Catálogo: filas 6..35
C1, C2 = 6, 35
cat_cols = [("U", "Producto", "in"), ("V", "Costo unit.", "in"), ("W", "Precio venta", "in"),
            ("X", "Precio x5+", "in"), ("Y", "Precio x10+", "in"), ("Z", "Precio x15+", "in"),
            ("AA", "Stock inicial", "in"), ("AB", "Comprado", "f"), ("AC", "Vendido", "f"),
            ("AD", "Stock actual", "f"), ("AE", "Estado", "f"), ("AF", "Margen %", "f"), ("AG", "Valor stock", "f")]
for col, t, k in cat_cols:
    hdr(f"{col}{H}", t, DARK if k == "in" else ACC)
section("U4", "Productos y stock")

# Vendedores: encabezado 38, filas 39..46
VH, V1, V2 = 38, 39, 46
section(f"U{VH-1}", "Vendedores y comisiones")
for col, t, k in [("U", "Vendedor", "in"), ("V", "% comisión", "in"), ("W", "Ventas del mes", "f"),
                  ("X", "Unid. mes", "f"), ("Y", "Comisión mes", "f"), ("Z", "Ventas totales", "f")]:
    hdr(f"{col}{VH}", t, DARK if k == "in" else ACC)

# Mensual: encabezado 50, filas 51..62, total 63
MH, M1 = 50, 51
section(f"U{MH-1}", "Resultado mes a mes (año elegido arriba)")
for col, t in [("U", "Mes"), ("V", "Ingresos"), ("W", "Costo mercadería"), ("X", "Comisiones"),
               ("Y", "Gastos"), ("Z", "Sueldos"), ("AA", "Ganancia"), ("AB", "Margen"), ("AC", "Compras stock"), ("AD", "Unidades")]:
    hdr(f"{col}{MH}", t, ACC)

# ------------------------------------------------------------------ fila 1-4: resumen siempre visible
ws["A1"] = "STOCKSTORE · Control financiero"
ws["A1"].font = Font(name=F, size=18, bold=True, color=DARK)
label("E1", "Cargás una fila por movimiento (azul). Lo gris se calcula solo. Amarillo = datos a completar.", 9, False, "6B7280", True)
label("A2", "Año", 9)
label("C2", "Mes (1-12)", 9)
inp("A3", 2026)
inp("C3", 12)
ws["B3"] = "=DATE($A$3,$C$3,1)"
ws["B3"].number_format = "mmm yyyy"
ws["B3"].font = Font(name=F, bold=True, color=ACC, size=10)
ws["B3"].alignment = Alignment(horizontal="center")
dvm = DataValidation(type="whole", operator="between", formula1="1", formula2="12")
ws.add_data_validation(dvm); dvm.add("C3")

INI, FIN = "DATE($A$3,$C$3,1)", "DATE($A$3,$C$3+1,1)"
def rng(c): return f"${c}${R1}:${c}${R2}"
def mes(col, extra=""):
    return f'SUMIFS({rng(col)},{rng("A")},">="&{INI},{rng("A")},"<"&{FIN}{extra})'
tiles = [
    ("E", "F", "Ventas del mes", "=" + mes("N"), MONEY),
    ("G", "H", "Ganancia del mes", "=" + mes("R"), MONEY),
    ("I", "K", "Egresos del mes (compras+gastos+sueldos)", "=" + mes("O"), MONEY),
    ("L", "M", "Unidades vendidas", "=" + mes("D", f',{rng("B")},"Venta"'), "#,##0"),
    ("N", "O", "Por cobrar", f'=SUMIFS({rng("N")},{rng("H")},"Pendiente")', MONEY),
    ("P", "Q", "Por pagar", f'=SUMIFS({rng("O")},{rng("H")},"Pendiente")', MONEY),
    ("R", "S", "Stock valorizado (a costo)", f"=SUM($AG${C1}:$AG${C2})", MONEY),
]
for a, b, lab, f, fmt in tiles:
    ws.merge_cells(f"{a}2:{b}2"); ws.merge_cells(f"{a}3:{b}3")
    hdr(f"{a}2", lab, DARK, 8)
    c = ws[f"{a}3"]
    c.value = f; c.number_format = fmt
    c.font = Font(name=F, size=14, bold=True, color=DARK)
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.fill = SOFT
ws.row_dimensions[2].height = 24
ws.row_dimensions[3].height = 26
ws.conditional_formatting.add("G3", CellIsRule(operator="lessThan", formula=["0"], font=Font(name=F, bold=True, color="B91C1C", size=14)))

# alertas fila 4
miss = f'COUNTIFS({rng("B")},"Venta",{rng("C")},"<>",{rng("P")},"")'
repo = f'COUNTIF($AE${C1}:$AE${C2},"REPONER")+COUNTIF($AE${C1}:$AE${C2},"SIN STOCK")'
ws["A4"] = (f'=IF({miss}>0,"⚠ "&{miss}&" venta(s) sin costo cargado (no suman ganancia hasta completar el costo).  ","")'
            f'&IF({repo}>0,"⚠ "&{repo}&" producto(s) para reponer.","")')
ws["A4"].font = Font(name=F, size=9, bold=True, color="B45309")

# configuración (derecha, filas 1-3)
label("U1", "Ajustes", 11, True, DARK)
label("U2", "Descuento 1ra compra / recompra", 9)
inp("V2", 0.05, "0%"); inp("W2", 0.10, "0%")
label("U3", "Avisar 'REPONER' con stock ≤", 9)
inp("V3", 1)
label("X2", "← promo de Stockstore: se aplica sola en cada venta según el cliente", 8, False, "6B7280", True)

# ------------------------------------------------------------------ fórmulas del libro
CAT = f"$U${C1}:$U${C2}"
def cat(col, r):
    return f"INDEX(${col}${C1}:${col}${C2},MATCH(C{r},{CAT},0))"
for r in range(R1, R2 + 1):
    for col, t, w, k in cols:
        c = ws[f"{col}{r}"]
        c.border = BOX
        if k == "in":
            c.font = INPUT
        else:
            c.font = CALC
            c.fill = CALC_FILL
    ws[f"A{r}"].number_format = DATE
    for col in "IKLNOPQR":
        ws[f"{col}{r}"].number_format = MONEY
    ws[f"J{r}"].number_format = "0%"
    ws[f"M{r}"].number_format = PCT
    # precio de lista según cantidad (escalones por mayor)
    lista = (f'IF(AND(N(D{r})>=15,{cat("Z",r)}<>""),{cat("Z",r)},IF(AND(N(D{r})>=10,{cat("Y",r)}<>""),{cat("Y",r)},'
             f'IF(AND(N(D{r})>=5,{cat("X",r)}<>""),{cat("X",r)},{cat("W",r)})))')
    ws[f"L{r}"] = (f'=IF(OR(C{r}="",AND(B{r}<>"Venta",B{r}<>"Compra stock")),"",IF(I{r}<>"",I{r},'
                   f'IFERROR(IF(B{r}="Venta",{lista},IF({cat("V",r)}="","",{cat("V",r)})),"")))')
    ws[f"M{r}"] = (f'=IF(B{r}<>"Venta","",IF(J{r}<>"",J{r},IF(OR(E{r}="",I{r}<>"",AND(N(D{r})>=5,IFERROR({cat("X",r)}<>"",FALSE))),0,'
                   f'IF(COUNTIFS(B${H}:B{r-1},"Venta",E${H}:E{r-1},E{r})>0,$W$2,$V$2))))')
    ws[f"N{r}"] = f'=IF(B{r}<>"Venta","",IFERROR(L{r}*D{r}*(1-M{r}),""))'
    ws[f"O{r}"] = (f'=IF(B{r}="Compra stock",IFERROR(L{r}*D{r},""),'
                   f'IF(OR(B{r}="Gasto",B{r}="Sueldo"),IF(K{r}="","",K{r}),""))')
    ws[f"P{r}"] = f'=IF(OR(B{r}<>"Venta",C{r}=""),"",IFERROR(IF({cat("V",r)}="","",{cat("V",r)}*D{r}),""))'
    ws[f"Q{r}"] = (f'=IF(OR(B{r}<>"Venta",F{r}="",N{r}=""),"",'
                   f'IFERROR(N{r}*INDEX($V${V1}:$V${V2},MATCH(F{r},$U${V1}:$U${V2},0)),0))')
    ws[f"R{r}"] = (f'=IF(B{r}="Venta",IF(OR(N{r}="",P{r}=""),"",N{r}-P{r}-N(Q{r})),'
                   f'IF(OR(B{r}="Gasto",B{r}="Sueldo"),IF(O{r}="","",-O{r}),""))')

ws.freeze_panes = "A6"

dv = lambda f, rg, strict=True: _dv(f, rg, strict)
def _dv(f, rg, strict):
    d = DataValidation(type="list", formula1=f, allow_blank=True)
    if not strict:
        d.errorStyle = "warning"
        d.error = "No está en la lista. Agregalo primero en la tabla de la derecha."
    ws.add_data_validation(d); d.add(rg)
dv('"Venta,Compra stock,Gasto,Sueldo"', f"B{R1}:B{R2}")
dv(CAT, f"C{R1}:C{R2}")
dv(f"$U${V1}:$U${V2}", f"F{R1}:F{R2}", strict=False)
dv('"Mercado Pago,Transferencia,Efectivo,Tarjeta"', f"G{R1}:G{R2}", strict=False)
dv('"Pagado,Pendiente"', f"H{R1}:H{R2}")
dv('"0%,5%,10%,15%,20%"', f"J{R1}:J{R2}", strict=False)

tipo_colors = {"Venta": ("DCFCE7", "14532D"), "Compra stock": ("DBEAFE", "1E3A8A"),
               "Gasto": ("FEE2E2", "7F1D1D"), "Sueldo": ("FCE7F3", "831843")}
for t, (bg, fg) in tipo_colors.items():
    ws.conditional_formatting.add(f"B{R1}:B{R2}", CellIsRule(operator="equal", formula=[f'"{t}"'],
                                  fill=fill(bg), font=Font(name=F, bold=True, color=fg)))
ws.conditional_formatting.add(f"H{R1}:H{R2}", CellIsRule(operator="equal", formula=['"Pendiente"'], fill=fill("FDE68A")))
ws.conditional_formatting.add(f"P{R1}:P{R2}", FormulaRule(formula=[f'AND($B{R1}="Venta",$C{R1}<>"",$P{R1}="")'], fill=fill("FCA5A5")))
ws.conditional_formatting.add(f"R{R1}:R{R2}", CellIsRule(operator="lessThan", formula=["0"], font=Font(name=F, color="B91C1C")))

ws["B5"].comment = Comment("Venta: completá producto, cantidad, cliente, quién vendió, medio y estado.\n"
                           "Compra stock: producto, cantidad, proveedor, estado (Pendiente = le debés).\n"
                           "Gasto / Sueldo: completá 'Monto gasto / sueldo' y en Notas qué fue.", "Stockstore")
ws["I5"].comment = Comment("Solo si vendiste o compraste a un precio distinto al de la tabla de productos. "
                           "Sirve también para dejar fijo el precio de una venta vieja si después cambiás el precio de lista.", "Stockstore")
ws["L5"].comment = Comment("Venta: precio de la tabla de productos (con precio por mayor según la cantidad de la fila).\n"
                           "Compra: costo unitario de la tabla.\nSi cargás 'Precio especial', usa ese.", "Stockstore")
ws["M5"].comment = Comment("5% si es la primera compra del cliente, 10% si ya compró (según filas anteriores). "
                           "No se aplica en ventas por mayor (5+ unidades de un producto con precio por mayor) ni con Precio especial. Se pisa con 'Desc. manual'. Sin cliente = 0%.", "Stockstore")
ws["P5"].comment = Comment("Costo de lo vendido, con el costo ACTUAL de la tabla de productos. En rojo = falta cargar el costo.", "Stockstore")
ws["R5"].comment = Comment("Venta: ingreso − costo − comisión. Gasto y sueldo: negativo. Compra de stock: no cuenta acá "
                           "(se vuelve costo cuando vendés el producto).", "Stockstore")

# ------------------------------------------------------------------ catálogo
catalog = [  # nombre, costo, precio, x5, x10, x15, stock inicial
    ("AirPods Pro 2", None, 30000, None, None, None, 2),
    ("Parlante JBL GO 4 PRO", None, 25000, None, None, None, 2),
    ("Combo cargador 20W + cable C a C", None, 13000, None, None, None, 1),
    ("Combo cargador 20W + cable C a Lightning", None, 13000, None, None, None, None),
    ("Battery pack MagSafe", None, 30000, None, None, None, 1),
    ("Ficha cargador iPhone 15 Pro Max", None, 7000, None, None, None, 1),
    ("Vaso térmico cafetero", None, 14000, None, None, None, None),
    ("Funda iPhone silicona", None, 5000, 3500, 3000, 2700, None),
    ("Funda iPhone transparente", None, 5000, 3500, 3000, 2700, None),
    ("Funda iPhone MagSafe", None, 5000, 3500, 3000, 2700, None),
]
for r in range(C1, C2 + 1):
    for col, t, k in cat_cols:
        c = ws[f"{col}{r}"]
        c.border = BOX
        c.font = INPUT if k == "in" else CALC
        if k != "in":
            c.fill = CALC_FILL
        if col in ("V", "W", "X", "Y", "Z"):
            c.number_format = MONEY
    ws[f"AB{r}"] = f'=IF(U{r}="","",SUMIFS({rng("D")},{rng("B")},"Compra stock",{rng("C")},U{r}))'
    ws[f"AC{r}"] = f'=IF(U{r}="","",SUMIFS({rng("D")},{rng("B")},"Venta",{rng("C")},U{r}))'
    ws[f"AD{r}"] = f'=IF(U{r}="","",N(AA{r})+AB{r}-AC{r})'
    ws[f"AE{r}"] = (f'=IF(U{r}="","",IF(AND(AA{r}="",AB{r}=0),"Cargar stock",IF(AD{r}<=0,"SIN STOCK",'
                    f'IF(AD{r}<=$V$3,"REPONER","OK"))))')
    ws[f"AF{r}"] = f'=IF(OR(U{r}="",V{r}="",W{r}=""),"",IF(W{r}=0,"",(W{r}-V{r})/W{r}))'
    ws[f"AF{r}"].number_format = PCT
    ws[f"AG{r}"] = f'=IF(OR(U{r}="",V{r}=""),"",MAX(AD{r},0)*V{r})'
    ws[f"AG{r}"].number_format = MONEY
    for col in ("AB", "AC", "AD", "AE"):
        ws[f"{col}{r}"].alignment = Alignment(horizontal="center")
for i, (n, cost, pr, x5, x10, x15, st) in enumerate(catalog):
    r = C1 + i
    ws[f"U{r}"], ws[f"W{r}"] = n, pr
    ws[f"V{r}"].fill = YELLOW
    for col, val in (("X", x5), ("Y", x10), ("Z", x15)):
        if val is not None:
            ws[f"{col}{r}"] = val
    if st is None:
        ws[f"AA{r}"].fill = YELLOW
    else:
        ws[f"AA{r}"] = st
ws["V5"].comment = Comment("Completá el costo de cada producto (amarillo). Sin costo, la venta no suma ganancia.", "Stockstore")
ws["X5"].comment = Comment("Precio por mayor (opcional). Se aplica solo cuando la fila de venta tiene 5, 10 o 15+ unidades. "
                           "Si un pedido mezcla productos en varias filas, usá 'Precio especial'.", "Stockstore")
ws["AA5"].comment = Comment("Stock que tenías al empezar a usar esta planilla. Después se mueve solo con compras y ventas.\n"
                            "Precios y stock de AirPods, JBL, battery y ficha: catálogo de Stockstore al 25/09/2026. "
                            "Combo $13.000, vaso $14.000 y fundas por cantidad: precios que pasaste en el chat.", "Stockstore")
for st, bg, fg in (("SIN STOCK", "FCA5A5", "7F1D1D"), ("REPONER", "FDE68A", "78350F"), ("OK", "BBF7D0", "14532D"),
                   ("Cargar stock", "E5E7EB", "374151")):
    ws.conditional_formatting.add(f"AE{C1}:AE{C2}", CellIsRule(operator="equal", formula=[f'"{st}"'], fill=fill(bg),
                                  font=Font(name=F, bold=True, color=fg)))

# ------------------------------------------------------------------ vendedores
for r in range(V1, V2 + 1):
    for col in "UVWXYZ":
        c = ws[f"{col}{r}"]; c.border = BOX
        if col in "UV":
            c.font = INPUT
        else:
            c.font = CALC; c.fill = CALC_FILL
    ws[f"V{r}"].number_format = "0%"
    ws[f"W{r}"] = f'=IF(U{r}="","",{mes("N", f",{rng(chr(70))},U{r}")})'
    ws[f"X{r}"] = f'=IF(U{r}="","",{mes("D", f",{rng(chr(70))},U{r},{rng(chr(66))},\"Venta\"")})'
    ws[f"Y{r}"] = f'=IF(U{r}="","",{mes("Q", f",{rng(chr(70))},U{r}")})'
    ws[f"Z{r}"] = f'=IF(U{r}="","",SUMIFS({rng("N")},{rng("F")},U{r}))'
    for col in "WYZ":
        ws[f"{col}{r}"].number_format = MONEY
ws[f"U{V1}"] = "Bauti"
ws[f"V{V1}"] = 0
ws[f"V{V1+1}"].fill = YELLOW
ws[f"U{V1+1}"].fill = YELLOW
label(f"U{V2+1}", "La comisión se descuenta sola de la ganancia de cada venta. Al pagarla NO la cargues como Sueldo (se contaría dos veces).",
      8, False, "6B7280", True)

# ------------------------------------------------------------------ mensual
for m in range(1, 13):
    r = M1 + m - 1
    a, b = f"DATE($A$3,{m},1)", f"DATE($A$3,{m}+1,1)"
    def s(col, extra=""):
        return f'SUMIFS({rng(col)},{rng("A")},">="&{a},{rng("A")},"<"&{b}{extra})'
    vals = {
        "U": (f"={a}", "mmmm"),
        "V": ("=" + s("N"), MONEY),
        "W": ("=" + s("P"), MONEY),
        "X": ("=" + s("Q"), MONEY),
        "Y": ("=" + s("O", f',{rng("B")},"Gasto"'), MONEY),
        "Z": ("=" + s("O", f',{rng("B")},"Sueldo"'), MONEY),
        "AA": ("=" + s("R"), MONEY),
        "AB": (f'=IF(V{r}=0,"",AA{r}/V{r})', PCT),
        "AC": ("=" + s("O", f',{rng("B")},"Compra stock"'), MONEY),
        "AD": ("=" + s("D", f',{rng("B")},"Venta"'), "#,##0"),
    }
    for col, (f, fmt) in vals.items():
        c = ws[f"{col}{r}"]
        c.value = f; c.number_format = fmt; c.border = BOX; c.font = CALC
        if m % 2 == 0:
            c.fill = SOFT
    ws[f"U{r}"].alignment = Alignment(horizontal="left", indent=1)
    ws[f"AA{r}"].font = Font(name=F, bold=True, size=10)
TR = M1 + 12
ws[f"U{TR}"] = "Total del año"
for col in ("V", "W", "X", "Y", "Z", "AA", "AC", "AD"):
    ws[f"{col}{TR}"] = f"=SUM({col}{M1}:{col}{TR-1})"
ws[f"AB{TR}"] = f'=IF(V{TR}=0,"",AA{TR}/V{TR})'
for col in ("U", "V", "W", "X", "Y", "Z", "AA", "AB", "AC", "AD"):
    c = ws[f"{col}{TR}"]
    c.font = Font(name=F, bold=True, size=10); c.border = BOX; c.fill = fill("D1FAE5")
    c.number_format = PCT if col == "AB" else ("#,##0" if col == "AD" else MONEY)
ws.conditional_formatting.add(f"AA{M1}:AA{TR}", CellIsRule(operator="lessThan", formula=["0"], font=Font(name=F, bold=True, color="B91C1C")))
label(f"U{TR+1}", "Ganancia = ingresos − costo de lo vendido − comisiones − gastos − sueldos. 'Compras stock' es plata que salió "
      "pero no resta acá: se vuelve costo cuando vendés.", 8, False, "6B7280", True)

ch = BarChart()
ch.type = "col"; ch.grouping = "clustered"
ch.title = "Ingresos vs ganancia por mes"
ch.add_data(Reference(ws, min_col=CI("V"), min_row=MH, max_row=M1 + 11), titles_from_data=True)
ch.add_data(Reference(ws, min_col=CI("AA"), min_row=MH, max_row=M1 + 11), titles_from_data=True)
ch.set_categories(Reference(ws, min_col=CI("U"), min_row=M1, max_row=M1 + 11))
ch.series[0].graphicalProperties.solidFill = DARK
ch.series[1].graphicalProperties.solidFill = "14B8A6"
ch.roundedCorners = False
ch.legend.position = "b"; ch.legend.overlay = False
ch.title.overlay = False
ch.x_axis.delete = False; ch.y_axis.delete = False
ch.x_axis.number_format = "mmm"
ch.y_axis.number_format = '"$"#,##0'
ch.height, ch.width = 8, 22
ws.add_chart(ch, f"U{TR+3}")

# ------------------------------------------------------------------ consulta rápida + guía (debajo del gráfico)
Q = TR + 21
section(f"U{Q}", "Consulta rápida: escribí un nombre")
inp(f"V{Q+1}", None, None)
ws.merge_cells(f"V{Q+1}:X{Q+1}")
label(f"U{Q+1}", "Cliente o proveedor →", 9)
name = f"$V${Q+1}"
rows_q = [
    ("Compras como cliente", f'=IF({name}="","",COUNTIFS({rng("B")},"Venta",{rng("E")},{name}))', "#,##0"),
    ("Total que gastó", f'=IF({name}="","",SUMIFS({rng("N")},{rng("B")},"Venta",{rng("E")},{name}))', MONEY),
    ("Última compra", f'=IF({name}="","",IF(V{Q+2}=0,"-",_xlfn.MAXIFS({rng("A")},{rng("B")},"Venta",{rng("E")},{name})))', DATE),
    ("Próxima compra le toca", f'=IF({name}="","",IF(V{Q+2}>0,"10% recompra","5% primera compra"))', "@"),
    ("Me debe (ventas pendientes)", f'=IF({name}="","",SUMIFS({rng("N")},{rng("B")},"Venta",{rng("E")},{name},{rng("H")},"Pendiente"))', MONEY),
    ("Le compré (como proveedor)", f'=IF({name}="","",SUMIFS({rng("O")},{rng("B")},"Compra stock",{rng("E")},{name}))', MONEY),
    ("Le debo (compras pendientes)", f'=IF({name}="","",SUMIFS({rng("O")},{rng("B")},"Compra stock",{rng("E")},{name},{rng("H")},"Pendiente"))', MONEY),
]
for i, (lab, f, fmt) in enumerate(rows_q):
    r = Q + 2 + i
    label(f"U{r}", lab, 9, False)
    c = ws[f"V{r}"]
    c.value = f; c.number_format = fmt; c.font = CALC; c.fill = CALC_FILL; c.border = BOX
    ws.merge_cells(f"V{r}:X{r}")

G = Q + 11
section(f"U{G}", "Cómo cargar (ejemplos)")
guide = [
    "Venta:  06/12/2026 | Venta | AirPods Pro 2 | 1 | Juan Pérez | Bauti | Mercado Pago | Pagado",
    "Venta por mayor:  06/12/2026 | Venta | Funda iPhone silicona | 15 | Tienda X | Bauti | Transferencia | Pagado  → $2.700 c/u solo",
    "Compra:  02/12/2026 | Compra stock | AirPods Pro 2 | 3 | Mayorista X | | Transferencia | Pendiente  (+3 al stock, suma a 'Por pagar')",
    "Gasto:  03/12/2026 | Gasto | | | Meta | | Tarjeta | Pagado | Monto gasto/sueldo: 8000 | Notas: publicidad reel JBL",
    "Sueldo:  05/12/2026 | Sueldo | | | Bauti | | Transferencia | Pagado | Monto gasto/sueldo: 50000 | Notas: retiro del mes",
    "Nuevo producto o vendedor: agregalo en su tabla de la derecha y aparece solo en los desplegables.",
    "Cuando cobrás o pagás algo 'Pendiente', cambiá el Estado a 'Pagado'.",
]
for i, t in enumerate(guide):
    label(f"U{G+1+i}", t, 9, False, "374151")

ws.sheet_properties.tabColor = DARK
wb.save(OUT)
print("ok")
