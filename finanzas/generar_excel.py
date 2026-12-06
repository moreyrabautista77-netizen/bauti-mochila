from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule, CellIsRule
from openpyxl.chart import BarChart, Reference
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter as L
import sys

OUT = sys.argv[1]
F = "Arial"
DARK = "1F2937"
ACC = "0F766E"
INPUT = Font(name=F, color="0000FF", size=10)
CALC = Font(name=F, color="000000", size=10)
LINK = Font(name=F, color="008000", size=10)
YELLOW = PatternFill("solid", fgColor="FFF59D")
HDR_FILL = PatternFill("solid", fgColor=DARK)
SOFT = PatternFill("solid", fgColor="F3F4F6")
CALC_FILL = PatternFill("solid", fgColor="EEF2F7")
thin = Side(style="thin", color="D1D5DB")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
MONEY = '"$"#,##0;("$"#,##0);"-"'
PCT = '0%;(0%);"-"'
DATE = "dd/mm/yyyy"

wb = Workbook()
ws_panel = wb.active
ws_panel.title = "Panel"
names = ["Ventas", "Productos", "Compras", "Proveedores", "Clientes", "Sueldos", "Gastos", "Config"]
S = {n: wb.create_sheet(n) for n in names}

def title(ws, text, sub):
    ws["A1"] = text
    ws["A1"].font = Font(name=F, size=16, bold=True, color=DARK)
    ws["A2"] = sub
    ws["A2"].font = Font(name=F, size=9, italic=True, color="6B7280")
    ws.sheet_view.showGridLines = False

def headers(ws, row, cols, widths, kinds):
    """kinds: 'in' input (yellow header strip), 'f' formula"""
    for i, (h, w, k) in enumerate(zip(cols, widths, kinds), start=1):
        c = ws.cell(row=row, column=i, value=h)
        c.font = Font(name=F, bold=True, color="FFFFFF", size=10)
        c.fill = HDR_FILL if k == "in" else PatternFill("solid", fgColor=ACC)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BOX
        ws.column_dimensions[L(i)].width = w
    ws.row_dimensions[row].height = 30
    ws.freeze_panes = ws.cell(row=row + 1, column=1)

def legend(ws, row, example):
    ws.cell(row=row, column=1, value=example).font = Font(name=F, size=9, italic=True, color="374151")

def fill_rows(ws, first, last, ncols, kinds, formulas, fmts):
    for r in range(first, last + 1):
        for ci in range(1, ncols + 1):
            c = ws.cell(row=r, column=ci)
            c.border = BOX
            k = kinds[ci - 1]
            if k == "in":
                c.font = INPUT
            else:
                c.font = CALC
                c.fill = CALC_FILL
                c.value = formulas[ci](r)
            if fmts.get(ci):
                c.number_format = fmts[ci]

def dv_list(ws, src, rng, strict=True):
    dv = DataValidation(type="list", formula1=src, allow_blank=True)
    if not strict:
        dv.errorStyle = "warning"
        dv.error = "Ese nombre no está en la lista. Cargalo primero en su hoja para que quede vinculado."
    ws.add_data_validation(dv)
    dv.add(rng)

# ---------------- CONFIG ----------------
c = S["Config"]
title(c, "Configuración", "Celdas amarillas = editables. Las listas alimentan los desplegables de todo el archivo.")
c["A4"], c["B4"] = "Descuento primera compra", 0.05
c["A5"], c["B5"] = "Descuento recompra", 0.10
c["A6"], c["B6"] = "Stock mínimo por defecto", 1
for r in (4, 5, 6):
    c[f"A{r}"].font = Font(name=F, bold=True, size=10)
    c[f"B{r}"].font = INPUT
    c[f"B{r}"].fill = YELLOW
    c[f"B{r}"].border = BOX
c["B4"].number_format = c["B5"].number_format = "0%"
c["C4"] = "Promo de Stockstore (dato del negocio)"
c["C5"] = "Promo de Stockstore (dato del negocio)"
c["C6"] = "Si el stock baja a este número, el producto pasa a REPONER"
for r in (4, 5, 6):
    c[f"C{r}"].font = Font(name=F, size=9, italic=True, color="6B7280")
lists = {
    "Medios de pago": ["Mercado Pago", "Transferencia", "Efectivo", "Tarjeta"],
    "Estado de venta": ["Pagado", "Pendiente"],
    "Categoría de gasto": ["Publicidad / Ads", "Envíos", "Packaging", "Comisiones MP / tarjeta",
                           "Servicios (cel, internet)", "Garantías / devoluciones", "Herramientas / apps", "Otros"],
    "Concepto sueldo": ["Sueldo", "Comisión", "Retiro del dueño", "Bono / aguinaldo"],
    "Categoría producto": ["Audio", "Cargadores", "Accesorios iPhone", "Otros"],
    "Origen cliente": ["Instagram", "WhatsApp", "Referido", "Otro"],
}
LIST_REF = {}
for i, (name, vals) in enumerate(lists.items()):
    col = 5 + i  # E..J
    cl = L(col)
    h = c.cell(row=8, column=col, value=name)
    h.font = Font(name=F, bold=True, color="FFFFFF", size=10)
    h.fill = HDR_FILL
    h.alignment = Alignment(wrap_text=True, horizontal="center")
    c.column_dimensions[cl].width = 22
    for j in range(15):
        cell = c.cell(row=9 + j, column=col, value=vals[j] if j < len(vals) else None)
        cell.font = INPUT
        cell.fill = YELLOW
        cell.border = BOX
    LIST_REF[name] = f"Config!${cl}$9:${cl}$23"
c.column_dimensions["A"].width = 28
c.column_dimensions["B"].width = 10
c.column_dimensions["C"].width = 30
c["E7"] = "Podés agregar opciones en los espacios vacíos de cada lista."
c["E7"].font = Font(name=F, size=9, italic=True, color="6B7280")

# ---------------- PRODUCTOS ----------------
p = S["Productos"]
title(p, "Productos y stock", "Azul/blanco = cargás vos · Gris = se calcula solo. El stock actual = inicial + compras − ventas.")
legend(p, 3, "Ej: AirPods Pro 2 | Audio | (proveedor) | costo 18000 | precio 30000 | stock inicial 2 | stock mín 1")
pc = ["Producto", "Categoría", "Proveedor", "Costo unitario ($)", "Precio venta ($)", "Margen ($)", "Margen %",
      "Stock inicial", "Comprado", "Vendido", "Stock actual", "Stock mínimo", "Estado",
      "Valor stock a costo ($)", "Valor stock a precio ($)", "Ingresos generados ($)", "Ganancia generada ($)", "_rank"]
pw = [28, 16, 20, 13, 13, 12, 9, 9, 10, 10, 10, 9, 12, 14, 14, 14, 14, 6]
pk = ["in", "in", "in", "in", "in", "f", "f", "in", "f", "f", "f", "in", "f", "f", "f", "f", "f", "f"]
headers(p, 4, pc, pw, pk)
P1, P2 = 5, 54
VR = "Ventas!$%s$5:$%s$504"
pf = {
    6: lambda r: f'=IF(OR(D{r}="",E{r}=""),"",E{r}-D{r})',
    7: lambda r: f'=IF(OR(D{r}="",E{r}="",E{r}=0),"",(E{r}-D{r})/E{r})',
    9: lambda r: f'=IF(A{r}="","",SUMIFS(Compras!$D$5:$D$504,Compras!$C$5:$C$504,A{r}))',
    10: lambda r: f'=IF(A{r}="","",SUMIFS(Ventas!$E$5:$E$504,Ventas!$D$5:$D$504,A{r}))',
    11: lambda r: f'=IF(A{r}="","",N(H{r})+I{r}-J{r})',
    13: lambda r: f'=IF(A{r}="","",IF(K{r}<=0,"SIN STOCK",IF(K{r}<=IF(L{r}="",Config!$B$6,L{r}),"REPONER","OK")))',
    14: lambda r: f'=IF(OR(A{r}="",D{r}=""),"",MAX(K{r},0)*D{r})',
    15: lambda r: f'=IF(OR(A{r}="",E{r}=""),"",MAX(K{r},0)*E{r})',
    16: lambda r: f'=IF(A{r}="","",SUMIFS(Ventas!$L$5:$L$504,Ventas!$D$5:$D$504,A{r}))',
    17: lambda r: f'=IF(A{r}="","",SUMIFS(Ventas!$O$5:$O$504,Ventas!$D$5:$D$504,A{r}))',
    18: lambda r: f'=IF(A{r}="","",P{r}+ROW()/1000000)',
}
fill_rows(p, P1, P2, 18, pk, pf, {4: MONEY, 5: MONEY, 6: MONEY, 7: PCT, 14: MONEY, 15: MONEY, 16: MONEY, 17: MONEY})
catalog = [("AirPods Pro 2", "Audio", 30000, 2), ("Parlante JBL GO 4 PRO", "Audio", 25000, 2),
           ("Combo cargador (ficha + cable tipo C)", "Cargadores", 16000, 1),
           ("Battery pack MagSafe", "Accesorios iPhone", 30000, 1),
           ("Ficha cargador iPhone 15 Pro Max", "Cargadores", 7000, 1)]
for i, (n, cat, pr, st) in enumerate(catalog):
    r = P1 + i
    p[f"A{r}"], p[f"B{r}"], p[f"E{r}"], p[f"H{r}"] = n, cat, pr, st
    p[f"D{r}"].fill = YELLOW
p["D4"].comment = Comment("Falta cargar el costo real de cada producto (amarillo). Sin costo, la ganancia no se puede calcular.", "Stockstore")
p["E5"].comment = Comment("Precios y stock inicial tomados del catálogo de Stockstore al 25/09/2026. Corregilos si cambiaron.", "Stockstore")
p.column_dimensions["R"].hidden = True
dv_list(p, LIST_REF["Categoría producto"], f"B{P1}:B{P2}")
dv_list(p, "Proveedores!$A$5:$A$54", f"C{P1}:C{P2}", strict=False)
rngM = f"M{P1}:M{P2}"
p.conditional_formatting.add(rngM, CellIsRule(operator="equal", formula=['"SIN STOCK"'], fill=PatternFill("solid", fgColor="FCA5A5"), font=Font(name=F, bold=True, color="7F1D1D")))
p.conditional_formatting.add(rngM, CellIsRule(operator="equal", formula=['"REPONER"'], fill=PatternFill("solid", fgColor="FDE68A"), font=Font(name=F, bold=True, color="78350F")))
p.conditional_formatting.add(rngM, CellIsRule(operator="equal", formula=['"OK"'], fill=PatternFill("solid", fgColor="BBF7D0"), font=Font(name=F, color="14532D")))

# ---------------- VENTAS ----------------
v = S["Ventas"]
title(v, "Ventas", "Cargás: fecha, cliente, producto, cantidad, medio y estado. Precio, descuento (5% primera / 10% recompra), costo y ganancia salen solos.")
legend(v, 3, "Ej: 06/12/2026 | Juan Pérez | AirPods Pro 2 | 1 | (precio especial vacío) | (desc. manual vacío) | Mercado Pago | Pagado")
vc = ["N°", "Fecha", "Cliente", "Producto", "Cant.", "Precio lista ($)", "Precio especial ($) opcional", "Precio aplicado ($)",
      "Desc. automático", "Desc. manual (opcional)", "Desc. aplicado", "Total cobrado ($)", "Costo unit. ($)",
      "Costo total ($)", "Ganancia ($)", "Medio de pago", "Estado", "Notas"]
vw = [6, 12, 22, 30, 7, 12, 13, 12, 11, 12, 10, 14, 12, 12, 12, 15, 11, 26]
vk = ["f", "in", "in", "in", "in", "f", "in", "f", "f", "in", "f", "f", "f", "f", "f", "in", "in", "in"]
headers(v, 4, vc, vw, vk)
V1, V2 = 5, 504
PA = "Productos!$A$5:$A$54"
vf = {
    1: lambda r: f'=IF(B{r}="","",ROW()-4)',
    6: lambda r: f'=IF(D{r}="","",IFERROR(INDEX(Productos!$E$5:$E$54,MATCH(D{r},{PA},0)),""))',
    8: lambda r: f'=IF(D{r}="","",IF(G{r}<>"",G{r},F{r}))',
    9: lambda r: f'=IF(C{r}="",0,IF(COUNTIF(C$4:C{r-1},C{r})>0,Config!$B$5,Config!$B$4))',
    11: lambda r: f'=IF(D{r}="","",IF(J{r}<>"",J{r},I{r}))',
    12: lambda r: f'=IF(OR(D{r}="",E{r}=""),"",IFERROR(H{r}*E{r}*(1-K{r}),""))',
    13: lambda r: f'=IF(D{r}="","",IFERROR(IF(INDEX(Productos!$D$5:$D$54,MATCH(D{r},{PA},0))="","",INDEX(Productos!$D$5:$D$54,MATCH(D{r},{PA},0))),""))',
    14: lambda r: f'=IF(OR(M{r}="",E{r}=""),"",M{r}*E{r})',
    15: lambda r: f'=IF(OR(L{r}="",N{r}=""),"",L{r}-N{r})',
}
fill_rows(v, V1, V2, 18, vk, vf, {2: DATE, 6: MONEY, 7: MONEY, 8: MONEY, 9: PCT, 10: "0%", 11: PCT, 12: MONEY, 13: MONEY, 14: MONEY, 15: MONEY})
dv_list(v, "Clientes!$A$5:$A$304", f"C{V1}:C{V2}", strict=False)
dv_list(v, PA, f"D{V1}:D{V2}")
dv_list(v, LIST_REF["Medios de pago"], f"P{V1}:P{V2}")
dv_list(v, LIST_REF["Estado de venta"], f"Q{V1}:Q{V2}")
dvd = DataValidation(type="list", formula1='"0%,5%,10%,15%,20%"', allow_blank=True)
v.add_data_validation(dvd); dvd.add(f"J{V1}:J{V2}")
v.conditional_formatting.add(f"Q{V1}:Q{V2}", CellIsRule(operator="equal", formula=['"Pendiente"'], fill=PatternFill("solid", fgColor="FDE68A")))
v.conditional_formatting.add(f"M{V1}:M{V2}", FormulaRule(formula=[f'AND($D{V1}<>"",$M{V1}="")'], fill=PatternFill("solid", fgColor="FCA5A5")))
v["I4"].comment = Comment("5% si es la primera compra del cliente, 10% si ya compró antes (según filas anteriores). Se pisa con 'Desc. manual'.", "Stockstore")
v["M4"].comment = Comment("Toma el costo actual de la hoja Productos. En rojo = falta cargar el costo de ese producto.", "Stockstore")
v["G4"].comment = Comment("Usalo si vendiste a un precio distinto al de lista, o para dejar fijo el precio histórico si después cambiás el precio de lista.", "Stockstore")

# ---------------- COMPRAS ----------------
co = S["Compras"]
title(co, "Compras a proveedores (reposición de stock)", "Cada compra suma stock al producto y deuda al proveedor hasta que la pagás.")
legend(co, 3, "Ej: 01/12/2026 | Mayorista X | AirPods Pro 2 | 3 | 18000 | 2500 envío | pagado 56500")
cc = ["Fecha", "Proveedor", "Producto", "Cantidad", "Costo unit. ($)", "Envío / otros ($)", "Total ($)", "Pagado ($)", "Saldo ($)", "Estado", "Notas"]
cw = [12, 22, 30, 9, 13, 13, 13, 13, 13, 12, 26]
ck = ["in", "in", "in", "in", "in", "in", "f", "in", "f", "f", "in"]
headers(co, 4, cc, cw, ck)
cf = {
    7: lambda r: f'=IF(C{r}="","",N(D{r})*N(E{r})+N(F{r}))',
    9: lambda r: f'=IF(C{r}="","",G{r}-N(H{r}))',
    10: lambda r: f'=IF(C{r}="","",IF(I{r}<=0,"Pagado","Debe"))',
}
fill_rows(co, 5, 504, 11, ck, cf, {1: DATE, 5: MONEY, 6: MONEY, 7: MONEY, 8: MONEY, 9: MONEY})
dv_list(co, "Proveedores!$A$5:$A$54", "B5:B504", strict=False)
dv_list(co, PA, "C5:C504")
co.conditional_formatting.add("J5:J504", CellIsRule(operator="equal", formula=['"Debe"'], fill=PatternFill("solid", fgColor="FDE68A")))

# ---------------- PROVEEDORES ----------------
pv = S["Proveedores"]
title(pv, "Proveedores", "Total comprado, pagado y deuda salen solos de la hoja Compras.")
legend(pv, 3, "Ej: Mayorista X | 11 5555-5555 | Buenos Aires (Once) | Auriculares y cargadores | envío por Andreani")
pvc = ["Proveedor", "Contacto", "Ciudad", "Qué vende", "Total comprado ($)", "Pagado ($)", "Deuda ($)", "Última compra", "N° compras", "Notas"]
pvw = [24, 18, 18, 26, 14, 14, 14, 13, 10, 30]
pvk = ["in", "in", "in", "in", "f", "f", "f", "f", "f", "in"]
headers(pv, 4, pvc, pvw, pvk)
pvf = {
    5: lambda r: f'=IF(A{r}="","",SUMIFS(Compras!$G$5:$G$504,Compras!$B$5:$B$504,A{r}))',
    6: lambda r: f'=IF(A{r}="","",SUMIFS(Compras!$H$5:$H$504,Compras!$B$5:$B$504,A{r}))',
    7: lambda r: f'=IF(A{r}="","",E{r}-F{r})',
    8: lambda r: f'=IF(A{r}="","",IF(I{r}=0,"",_xlfn.MAXIFS(Compras!$A$5:$A$504,Compras!$B$5:$B$504,A{r})))',
    9: lambda r: f'=IF(A{r}="","",COUNTIF(Compras!$B$5:$B$504,A{r}))',
}
fill_rows(pv, 5, 54, 10, pvk, pvf, {5: MONEY, 6: MONEY, 7: MONEY, 8: DATE})
pv.conditional_formatting.add("G5:G54", CellIsRule(operator="greaterThan", formula=["0"], fill=PatternFill("solid", fgColor="FDE68A")))

# ---------------- CLIENTES ----------------
cl = S["Clientes"]
title(cl, "Clientes", "Compras, total gastado, última compra y descuento que le corresponde salen solos de Ventas.")
legend(cl, 3, "Ej: Juan Pérez | 379 4123456 / @juanp | Corrientes Capital | Instagram")
clc = ["Cliente", "Contacto (cel / IG)", "Zona", "Cómo llegó", "N° compras", "Unidades", "Total gastado ($)", "Ganancia que dejó ($)",
       "Última compra", "Días sin comprar", "Próxima compra", "Notas", "_rank"]
clw = [24, 22, 18, 13, 10, 10, 14, 14, 13, 11, 16, 28, 6]
clk = ["in", "in", "in", "in", "f", "f", "f", "f", "f", "f", "f", "in", "f"]
headers(cl, 4, clc, clw, clk)
clf = {
    5: lambda r: f'=IF(A{r}="","",COUNTIF(Ventas!$C$5:$C$504,A{r}))',
    6: lambda r: f'=IF(A{r}="","",SUMIFS(Ventas!$E$5:$E$504,Ventas!$C$5:$C$504,A{r}))',
    7: lambda r: f'=IF(A{r}="","",SUMIFS(Ventas!$L$5:$L$504,Ventas!$C$5:$C$504,A{r}))',
    8: lambda r: f'=IF(A{r}="","",SUMIFS(Ventas!$O$5:$O$504,Ventas!$C$5:$C$504,A{r}))',
    9: lambda r: f'=IF(A{r}="","",IF(E{r}=0,"",_xlfn.MAXIFS(Ventas!$B$5:$B$504,Ventas!$C$5:$C$504,A{r})))',
    10: lambda r: f'=IF(OR(A{r}="",I{r}=""),"",TODAY()-I{r})',
    11: lambda r: f'=IF(A{r}="","",IF(E{r}>0,"10% recompra","5% primera compra"))',
    13: lambda r: f'=IF(A{r}="","",G{r}+ROW()/1000000)',
}
fill_rows(cl, 5, 304, 13, clk, clf, {7: MONEY, 8: MONEY, 9: DATE, 10: "0"})
cl.column_dimensions["M"].hidden = True
dv_list(cl, LIST_REF["Origen cliente"], "D5:D304")
cl.conditional_formatting.add("J5:J304", CellIsRule(operator="greaterThan", formula=["60"], fill=PatternFill("solid", fgColor="FDE68A")))
cl["J4"].comment = Comment("En amarillo: más de 60 días sin comprar. Buen candidato para escribirle con el 10% de recompra.", "Stockstore")

# ---------------- SUELDOS ----------------
su = S["Sueldos"]
title(su, "Sueldos, comisiones y retiros", "Cuenta en el mes de la fecha de pago. Si te pagás a vos, cargalo como 'Retiro del dueño'.")
legend(su, 3, "Ej: 05/12/2026 | Bauti | Retiro del dueño | 50000 | Transferencia")
suc = ["Fecha de pago", "Persona", "Concepto", "Monto ($)", "Medio de pago", "Notas"]
suw = [13, 22, 20, 14, 16, 36]
suk = ["in"] * 6
headers(su, 4, suc, suw, suk)
fill_rows(su, 5, 504, 6, suk, {}, {1: DATE, 4: MONEY})
dv_list(su, LIST_REF["Concepto sueldo"], "C5:C504")
dv_list(su, LIST_REF["Medios de pago"], "E5:E504")

# ---------------- GASTOS ----------------
g = S["Gastos"]
title(g, "Gastos del negocio", "Todo lo que no es mercadería ni sueldos: publicidad, envíos, packaging, comisiones, etc.")
legend(g, 3, "Ej: 03/12/2026 | Publicidad / Ads | Promo reel JBL | 8000 | Tarjeta")
gc = ["Fecha", "Categoría", "Descripción", "Monto ($)", "Medio de pago", "Notas"]
gw = [12, 24, 34, 14, 16, 30]
gk = ["in"] * 6
headers(g, 4, gc, gw, gk)
fill_rows(g, 5, 504, 6, gk, {}, {1: DATE, 4: MONEY})
dv_list(g, LIST_REF["Categoría de gasto"], "B5:B504")
dv_list(g, LIST_REF["Medios de pago"], "E5:E504")

# ---------------- PANEL ----------------
d = ws_panel
d.sheet_view.showGridLines = False
d.column_dimensions["A"].width = 2
for col, w in zip("BCDEFGHIJ", [34, 14, 14, 14, 14, 24, 14, 13, 15]):
    d.column_dimensions[col].width = w
d["B1"] = "STOCKSTORE · Control financiero"
d["B1"].font = Font(name=F, size=20, bold=True, color=DARK)
d["B2"] = "Todo se calcula solo desde las otras hojas. Solo cambiás Año y Mes (amarillo) para ver otro período."
d["B2"].font = Font(name=F, size=9, italic=True, color="6B7280")
d["B4"], d["D4"] = "Año", "Mes (1-12)"
d["C4"], d["E4"] = 2026, 12
for a in ("B4", "D4"):
    d[a].font = Font(name=F, bold=True, size=11); d[a].alignment = Alignment(horizontal="right")
for a in ("C4", "E4"):
    d[a].font = Font(name=F, color="0000FF", bold=True, size=11); d[a].fill = YELLOW; d[a].border = BOX
    d[a].alignment = Alignment(horizontal="center")
d.merge_cells("F4:G4")
d["F4"] = '=DATE($C$4,$E$4,1)'
d["F4"].number_format = "mmmm yyyy"
d["F4"].font = Font(name=F, bold=True, size=11, color=ACC)
dvm = DataValidation(type="whole", operator="between", formula1="1", formula2="12"); d.add_data_validation(dvm); dvm.add("E4")

INI = 'DATE($C$4,$E$4,1)'
FIN = 'DATE($C$4,$E$4+1,1)'
def mes_sum(col, sheet, datecol, n1=5, n2=504):
    return (f'SUMIFS({sheet}!${col}${n1}:${col}${n2},{sheet}!${datecol}${n1}:${datecol}${n2},">="&{INI},'
            f'{sheet}!${datecol}${n1}:${datecol}${n2},"<"&{FIN})')
kpis = [
    [("Ventas del mes", "=" + mes_sum("L", "Ventas", "B"), MONEY),
     ("Ganancia bruta del mes", "=" + mes_sum("O", "Ventas", "B"), MONEY),
     ("Ganancia neta del mes", f'={mes_sum("O","Ventas","B")}-{mes_sum("D","Gastos","A")}-{mes_sum("D","Sueldos","A")}', MONEY),
     ("Unidades vendidas", "=" + mes_sum("E", "Ventas", "B"), "#,##0")],
    [("Stock valorizado (a costo)", "=SUM(Productos!$N$5:$N$54)", MONEY),
     ("Por cobrar (ventas pendientes)", '=SUMIFS(Ventas!$L$5:$L$504,Ventas!$Q$5:$Q$504,"Pendiente")', MONEY),
     ("Deuda con proveedores", "=SUM(Compras!$I$5:$I$504)", MONEY),
     ("Productos para reponer", '=COUNTIF(Productos!$M$5:$M$54,"REPONER")+COUNTIF(Productos!$M$5:$M$54,"SIN STOCK")', "#,##0")],
]
tile_cols = ["B", "D", "F", "H"]
for ri, row in enumerate(kpis):
    lr, vr = 6 + ri * 3, 7 + ri * 3
    for (lab, f, fmt), col in zip(row, tile_cols):
        ci = d[col].column if False else None
        c1 = col; c2 = L(ord(col) - 64 + 1)
        if col == "H":
            c2 = "J"
        d.merge_cells(f"{c1}{lr}:{c2}{lr}"); d.merge_cells(f"{c1}{vr}:{c2}{vr}")
        d[f"{c1}{lr}"] = lab
        d[f"{c1}{lr}"].font = Font(name=F, size=9, bold=True, color="FFFFFF")
        d[f"{c1}{lr}"].fill = PatternFill("solid", fgColor=DARK if ri == 0 else ACC)
        d[f"{c1}{lr}"].alignment = Alignment(horizontal="center")
        d[f"{c1}{vr}"] = f
        d[f"{c1}{vr}"].number_format = fmt
        d[f"{c1}{vr}"].font = Font(name=F, size=16, bold=True, color=DARK)
        d[f"{c1}{vr}"].alignment = Alignment(horizontal="center", vertical="center")
        d[f"{c1}{vr}"].fill = SOFT
    d.row_dimensions[vr].height = 30

# alerta de costos faltantes
d["B12"] = '=IF(COUNTIFS(Ventas!$D$5:$D$504,"<>",Ventas!$M$5:$M$504,"")>0,"⚠ Hay "&COUNTIFS(Ventas!$D$5:$D$504,"<>",Ventas!$M$5:$M$504,"")&" venta(s) sin costo cargado: esas ventas NO suman ganancia hasta que cargues el costo en Productos.","✓ Todas las ventas tienen costo cargado.")'
d["B12"].font = Font(name=F, size=10, bold=True, color="B45309")

# Resultado mensual
d["B14"] = "Resultado mensual"
d["B14"].font = Font(name=F, size=13, bold=True, color=DARK)
mh = ["Mes", "Ventas ($)", "Costo mercadería ($)", "Ganancia bruta ($)", "Gastos ($)", "Sueldos / retiros ($)", "Ganancia neta ($)", "Margen neto", "Compras de stock ($)"]
for i, h in enumerate(mh):
    c = d.cell(row=15, column=2 + i, value=h)
    c.font = Font(name=F, bold=True, color="FFFFFF", size=9); c.fill = HDR_FILL
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BOX
d.row_dimensions[15].height = 30
for m in range(1, 13):
    r = 15 + m
    a = f'DATE($C$4,{m},1)'; b = f'DATE($C$4,{m}+1,1)'
    def s(col, sh, dc):
        return f'SUMIFS({sh}!${col}$5:${col}$504,{sh}!${dc}$5:${dc}$504,">="&{a},{sh}!${dc}$5:${dc}$504,"<"&{b})'
    vals = [f"={a}", "=" + s("L", "Ventas", "B"), "=" + s("N", "Ventas", "B"), "=" + s("O", "Ventas", "B"),
            "=" + s("D", "Gastos", "A"), "=" + s("D", "Sueldos", "A"), f"=E{r}-F{r}-G{r}",
            f'=IF(C{r}=0,"",H{r}/C{r})', "=" + s("G", "Compras", "A")]
    fmts = ["mmmm", MONEY, MONEY, MONEY, MONEY, MONEY, MONEY, PCT, MONEY]
    for i, (val, fm) in enumerate(zip(vals, fmts)):
        c = d.cell(row=r, column=2 + i, value=val)
        c.number_format = fm; c.border = BOX; c.font = CALC
        if m % 2 == 0: c.fill = SOFT
        if i == 0: c.alignment = Alignment(horizontal="left", indent=1)
    d.cell(row=r, column=8).font = Font(name=F, bold=True, size=10)
tr = 28
d[f"B{tr}"] = "Total del año"
for i, col in enumerate("CDEFGHJ"):
    d[f"{col}{tr}"] = f"=SUM({col}16:{col}27)"
d[f"I{tr}"] = f'=IF(C{tr}=0,"",H{tr}/C{tr})'
for col in "BCDEFGHIJ":
    c = d[f"{col}{tr}"]; c.font = Font(name=F, bold=True, size=10); c.border = BOX
    c.fill = PatternFill("solid", fgColor="D1FAE5")
    c.number_format = PCT if col == "I" else MONEY
d.conditional_formatting.add("H16:H28", CellIsRule(operator="lessThan", formula=["0"], font=Font(name=F, bold=True, color="B91C1C")))
d["B29"] = ("Ganancia neta = ventas − costo de lo vendido − gastos − sueldos. 'Compras de stock' es plata que salió de caja "
            "pero NO se resta acá: se cuenta como costo recién cuando vendés ese producto.")
d["B29"].font = Font(name=F, size=8, italic=True, color="6B7280")

# Stock
d["B31"] = "Stock"
d["B31"].font = Font(name=F, size=13, bold=True, color=DARK)
for i, h in enumerate(["Producto", "Stock actual", "Stock mínimo", "Estado"]):
    c = d.cell(row=32, column=2 + i, value=h)
    c.font = Font(name=F, bold=True, color="FFFFFF", size=9); c.fill = HDR_FILL; c.border = BOX
    c.alignment = Alignment(horizontal="center")
for k in range(15):
    r, pr = 33 + k, 5 + k
    d[f"B{r}"] = f'=IF(Productos!A{pr}="","",Productos!A{pr})'
    d[f"C{r}"] = f'=IF(Productos!A{pr}="","",Productos!K{pr})'
    d[f"D{r}"] = f'=IF(Productos!A{pr}="","",IF(Productos!L{pr}="",Config!$B$6,Productos!L{pr}))'
    d[f"E{r}"] = f'=IF(Productos!A{pr}="","",Productos!M{pr})'
    for col in "BCDE":
        d[f"{col}{r}"].font = LINK; d[f"{col}{r}"].border = BOX
        if col != "B": d[f"{col}{r}"].alignment = Alignment(horizontal="center")
d.conditional_formatting.add("E33:E47", CellIsRule(operator="equal", formula=['"SIN STOCK"'], fill=PatternFill("solid", fgColor="FCA5A5"), font=Font(name=F, bold=True, color="7F1D1D")))
d.conditional_formatting.add("E33:E47", CellIsRule(operator="equal", formula=['"REPONER"'], fill=PatternFill("solid", fgColor="FDE68A"), font=Font(name=F, bold=True, color="78350F")))
d.conditional_formatting.add("E33:E47", CellIsRule(operator="equal", formula=['"OK"'], fill=PatternFill("solid", fgColor="BBF7D0"), font=Font(name=F, color="14532D")))

def top(r0, label, heads, rank_rng, name_rng, cols_src):
    d[f"G{r0}"] = label
    d[f"G{r0}"].font = Font(name=F, size=13, bold=True, color=DARK)
    for i, h in enumerate(heads):
        c = d.cell(row=r0 + 1, column=7 + i, value=h)
        c.font = Font(name=F, bold=True, color="FFFFFF", size=9); c.fill = HDR_FILL; c.border = BOX
        c.alignment = Alignment(horizontal="center", wrap_text=True)
    for k in range(1, 6):
        r = r0 + 1 + k
        key = f'LARGE({rank_rng},{k})'
        pos = f'MATCH({key},{rank_rng},0)'
        guard = f'IFERROR(IF(INT({key})<=0,"",'
        d[f"G{r}"] = f'={guard}INDEX({name_rng},{pos})),"")'
        for j, src in enumerate(cols_src):
            col = L(8 + j)
            d[f"{col}{r}"] = f'={guard}INDEX({src},{pos})),"")'
            d[f"{col}{r}"].number_format = MONEY if j > 0 else "#,##0"
            d[f"{col}{r}"].alignment = Alignment(horizontal="center")
        for col in "GHIJ"[:1 + len(cols_src)]:
            d[f"{col}{r}"].font = LINK; d[f"{col}{r}"].border = BOX

top(31, "Top 5 clientes", ["Cliente", "Compras", "Total gastado ($)", "Ganancia ($)"],
    "Clientes!$M$5:$M$304", "Clientes!$A$5:$A$304",
    ["Clientes!$E$5:$E$304", "Clientes!$G$5:$G$304", "Clientes!$H$5:$H$304"])
top(39, "Top 5 productos", ["Producto", "Vendidos", "Ingresos ($)", "Ganancia ($)"],
    "Productos!$R$5:$R$54", "Productos!$A$5:$A$54",
    ["Productos!$J$5:$J$54", "Productos!$P$5:$P$54", "Productos!$Q$5:$Q$54"])

ch = BarChart()
ch.type = "col"; ch.grouping = "clustered"
ch.title = "Ventas vs ganancia neta por mes"
ch.y_axis.title = None
data = Reference(d, min_col=3, max_col=3, min_row=15, max_row=27)
data2 = Reference(d, min_col=8, max_col=8, min_row=15, max_row=27)
ch.add_data(data, titles_from_data=True); ch.add_data(data2, titles_from_data=True)
ch.set_categories(Reference(d, min_col=2, min_row=16, max_row=27))
ch.series[0].graphicalProperties.solidFill = DARK
ch.series[1].graphicalProperties.solidFill = "14B8A6"
ch.roundedCorners = False
ch.legend.position = "b"; ch.legend.overlay = False
ch.title.overlay = False
ch.x_axis.delete = False; ch.y_axis.delete = False
ch.x_axis.number_format = "mmm"
ch.y_axis.number_format = '"$"#,##0'
ch.height, ch.width = 9, 18
d.add_chart(ch, "L14")

# indice de hojas
d["L4"] = "Hojas:"
d["L4"].font = Font(name=F, bold=True, size=10)
for i, n in enumerate(names[:-1]):
    d.column_dimensions[L(13 + i)].width = 13
    cell = d.cell(row=4, column=13 + i, value=n)
    cell.hyperlink = f"#'{n}'!A1"
    cell.font = Font(name=F, size=10, color="0563C1", underline="single")

for ws in wb.worksheets:
    ws.sheet_properties.tabColor = DARK if ws.title == "Panel" else (ACC if ws.title in ("Ventas", "Productos") else "9CA3AF")
    for row in ws.iter_rows(min_row=1, max_row=3):
        for c in row:
            if c.font and c.font.name != F:
                c.font = Font(name=F, size=c.font.size, bold=c.font.bold, italic=c.font.italic, color=c.font.color)
d.page_setup.orientation = "landscape"
d.page_setup.fitToWidth = 1
d.page_setup.fitToHeight = 1
d.sheet_properties.pageSetUpPr.fitToPage = True
d.print_area = "A1:W48"
wb.save(OUT)
print("ok")
