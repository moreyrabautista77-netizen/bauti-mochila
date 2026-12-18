# StockStore en Shopify

La tienda del artifact de StockStore pasada a Shopify: tema propio con el mismo diseño (negro + naranja, Archivo/DM Sans) y los 20 productos listos para importar.

| Archivo | Para qué |
|---|---|
| `stockstore-tema.zip` | El tema. Se sube en **Tienda online › Temas › Agregar tema › Subir archivo zip**. |
| `productos.csv` | Los 20 productos con precios, precio tachado, stock, talles/colores y fotos. **Productos › Importar**. |
| `imagenes/` | Las 46 fotos y el logo sacados del artifact. El CSV las toma desde GitHub, así que no hay que subirlas a mano. |
| `theme/` | El código del tema (por si hay que tocar algo). |
| `tools/exportar_productos.py` | Vuelve a generar el CSV desde el HTML del artifact. |

## Pasos (en este orden)

1. **Configuración › Tienda**: moneda **Peso argentino (ARS)**. En *Formato de moneda* poné `${{amount_no_decimals_with_comma_separator}}` para que se vea `$32.000`.
2. **Productos › Importar** → `productos.csv`. Marcá *Publicar en todos los canales*.
3. **Productos › Colecciones › Crear colección**, tipo *Automatizada*, condición *Tipo de producto es igual a …*. El nombre importa porque la portada las busca por ese nombre:

   | Colección | Condición |
   |---|---|
   | Ropa | Tipo = Ropa |
   | Zapatillas | Tipo = Zapatillas |
   | Medias | Tipo = Medias |
   | Fundas | Tipo = Fundas |
   | Auriculares | Tipo = Auriculares |
   | Cargadores | Tipo = Cargadores |
   | Vasos cafeteros | Tipo = Vaso cafeteros |
   | Tecnología | Tipo = Auriculares **o** Tipo = Cargadores (*cualquier condición*) |

   Perfumes, Pods, Parlantes y Baterías estaban en el artifact pero sin productos; creálas cuando tengas productos y aparecen solas.
4. **Tienda online › Temas** → subir `stockstore-tema.zip` → *Publicar*. En *Personalizar* se cambian textos, logo, WhatsApp, color, etc.
5. **Descuentos por cantidad** (ver abajo). Sin esto el tema *muestra* las escalas pero Shopify cobra el precio normal.
6. **Configuración › Pagos**: activá Mercado Pago (está disponible para tiendas de Argentina). **Configuración › Envíos**: zona Corrientes Capital y resto del país.

## Precios por cantidad

En el artifact las escalas se calculaban en el carrito. Shopify no lo hace solo: el tema lee etiquetas `escala:CANTIDAD:TOTAL` (ya vienen en el CSV) para mostrar la tabla, y el cobro real se hace con **Descuentos › Crear descuento › Monto de descuento en productos › Automático**, con *Monto fijo*, *Requisito mínimo: cantidad mínima de artículos* y **sin** marcar "aplicar una vez por pedido":

| Productos / colección | Mínimo | Descuento por unidad | Queda |
|---|---|---|---|
| Colección Medias (Adidas + Nike se suman) | 3 | $667 | $6.333 c/u (3 por ~$19.000) |
| Colección Medias | 12 | $4.083 | $2.917 c/u (12 por ~$35.000) |
| Fundas iPhone | 5 | $1.500 | $3.500 c/u |
| Fundas iPhone | 10 | $2.000 | $3.000 c/u |
| Fundas iPhone | 15 | $2.300 | $2.700 c/u |
| Vaso Cafetero Stanley | 2 | $2.000 | $12.000 c/u |
| AirPods Pro 2 | 2 | $2.000 | $20.000 c/u |

Cuando dos descuentos aplican a la vez, Shopify toma el mejor. Si cambiás una escala, cambiá **la etiqueta del producto y el descuento**: no se sincronizan solos.

## Lo que cambia respecto del artifact

- **Se cobra en Shopify**, no por WhatsApp. El botón *Enviar pedido por WhatsApp* sigue en el carrito para quien prefiera pedir así.
- **Precio por transferencia** ($28.900 en remeras): Shopify no permite precio distinto por medio de pago. Quedó escrito en la descripción; si querés cobrarlo, hacé un código de descuento.
- **Remeras a pedido**: se pueden comprar sin stock (política "continuar vendiendo") y muestran "A pedido · llega en 2 a 7 días".
- **Nike Kobe Mamba Rage Dark Grey**: en el artifact tenía talles 36 a 44 cargados, pero el título dice talle 42 y hay 1 par. Se importó sin selector de talle. Revisalo.
- **Vaso Stanley**: stock 2 repartido 1 negro y 1 rojo. Ajustalo si no es así.
- No se pasaron: el modo drop (estaba desactivado), el cupón `CURIOSO` (crealo como código en Descuentos si lo querés) ni la foto "en uso" con hover (en Shopify la segunda foto aparece al pasar el mouse).

## Volver a generar el CSV

```bash
RAMA=main python3 tools/exportar_productos.py tienda.html .
```
`tienda.html` es el HTML del artifact. `RAMA` es la rama de GitHub desde donde Shopify descarga las fotos.
