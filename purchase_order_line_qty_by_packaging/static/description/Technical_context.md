# Technical Context — `purchase_order_line_qty_by_packaging`

## Módulo
| Campo | Valor |
|---|---|
| **Nombre técnico** | `purchase_order_line_qty_by_packaging` |
| **Nombre legible** | Purchase Order Line Qty By Packaging |
| **Versión** | 18.0.1.1.0 |
| **Autor original** | AvanzOSC (fork mantenido por KLO) |
| **Licencia** | AGPL-3 |
| **Categoría** | Inventory/Purchase |
| **Dependencias** | `purchase_stock`, `stock_move_qty_by_packaging` |
| **Ubicación** | `/opt/odoo18_desarrollo/extra-addons/klo/avz-odoo-addons/purchase_order_line_qty_by_packaging/` |
| **Odoo versión** | 18.0 Community |

---

## Descripción

Módulo fork de AvanzOSC que añade a las líneas de pedido de compra
(`purchase.order.line`) la gestión de compra **por empaquetado**: los campos
**"Emplaquetado"** (`product_packaging_id`) y **"Cantidad de embalaje"**
(`product_packaging_qty`), así como su propagación a los movimientos de stock y
su visualización en el informe de pedido de compra.

Odoo 18 ya incluye de forma nativa en `purchase.order.line` los campos
`product_packaging_id` y `product_packaging_qty` como campos *computed*
(`store=True, readonly=False`). Este fork los **redefine como campos manuales**
(`compute=False, precompute=False`) y replica el comportamiento mediante
`@api.onchange`, manteniendo la lógica heredada de la rama v14 de AvanzOSC.

---

## Campos añadidos / redefinidos

### `purchase.order.line`

| Campo | Tipo | String | Descripción |
|---|---|---|---|
| `product_packaging_id` | `Many2one` (`product.packaging`) | Packaging | Redefinido como manual (`compute=False, precompute=False`). Empaquetado de compra del producto. |
| `product_packaging_qty` | `Float` | Pack. Quantity | Redefinido como manual (`compute=False, precompute=False`). Cantidad de embalajes. |

> La relación **"Cantidad de embalaje → Cantidad"** (`product_packaging_qty → product_qty`)
> la sigue gestionando el compute del núcleo de `purchase`: `_compute_product_qty`
> (`@api.depends('product_packaging_qty')`), que NO se toca en este módulo.

---

## Lógica (métodos sobreescritos)

Archivo: `models/purchase_order_line.py` — `_inherit = "purchase.order.line"`

### `_onchange_product_packaging_id` — al elegir empaquetado
```python
@api.onchange("product_packaging_id")
def _onchange_product_packaging_id(self):
    if self.product_packaging_id:
        self.product_packaging_qty = 1
        self.product_qty = self.product_packaging_id.qty
    else:
        self.product_packaging_qty = 0
        self.product_qty = 1
```
Al seleccionar "Emplaquetado" fija `Cantidad de embalaje = 1` y `Cantidad = empaquetado.qty`.

### `_onchange_product_qty` — **KLO: neutralizado (no-op)**
```python
@api.onchange("product_qty")
def _onchange_product_qty(self):
    # KLO: no se recalcula product_packaging_qty al modificar product_qty.
    # Así la columna "Cantidad" es editable de forma independiente, alineado
    # con el comportamiento de los pedidos de venta. La dirección inversa
    # (product_packaging_qty -> product_qty) sigue gestionada por el compute
    # _compute_product_qty del núcleo de purchase.
    return
```

> **Motivo del cambio (KLO, 18.0.1.1.0):** la versión anterior recalculaba
> `product_packaging_qty = product_qty / empaquetado.qty` cada vez que se cambiaba
> "Cantidad", lo que impedía editar "Cantidad" de forma independiente. Se dejó como
> no-op **conservando el decorador** para no romper el sombreado frente al método
> homónimo `_onchange_product_qty` del módulo `sale_picking_return_containers`.
> Comportamiento final: **solo** `product_packaging_qty → product_qty` (unidireccional),
> igual que en pedidos de venta.

### `onchange_product_id` — sugerir empaquetado por defecto
```python
@api.onchange("product_id")
def onchange_product_id(self):
    res = super().onchange_product_id()
    if self.product_id and self.product_id.packaging_ids:
        packagings = self.product_id.packaging_ids.filtered(lambda x: x.purchase)
        if packagings:
            self.product_packaging_id = packagings[0].id
    return res
```
Al elegir producto, preselecciona el primer empaquetado de compra disponible.

### `_prepare_stock_move_vals` — propagar empaquetado al movimiento de stock
```python
def _prepare_stock_move_vals(self, picking, price_unit, product_qty, product_uom):
    res = super()._prepare_stock_move_vals(picking, price_unit, product_qty, product_uom)
    if self.product_packaging_id:
        res.update({"product_packaging_id": self.product_packaging_id.id})
    return res
```

### `stock.picking` — `button_force_done_detailed_operations`
Archivo: `models/stock_picking.py` — al forzar el cierre de operaciones detalladas,
propaga `product_packaging_qty` de la línea de compra a las `move_line_ids`.

---

## Vistas modificadas

### Lista de líneas del pedido de compra — `purchase_order_views.xml`
Hereda `purchase.purchase_order_form`. Añade, **antes de `product_qty`**:
- `product_packaging_id` — `optional="show"`, `groups="product.group_stock_packaging"`, con context para listar/crear empaquetados.
- `product_packaging_qty` — `optional="show"`, `groups="product.group_stock_packaging"`, invisible sin producto ni empaquetado.

También reemplaza los `xpath` previos de esos campos (para evitar duplicados con el core).

### Informes — `report/report_purchaseorder_document.xml`
Hereda `purchase.report_purchasequotation_document` y `purchase.report_purchaseorder_document`.
Añade la columna **"Qty Package"** (cantidad + empaquetado) antes de la columna de cantidad.

---

## Estructura de archivos

```
purchase_order_line_qty_by_packaging/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   ├── purchase_order_line.py   ← campos + onchanges (con el no-op KLO)
│   └── stock_picking.py         ← button_force_done_detailed_operations
├── views/
│   └── purchase_order_views.xml
├── report/
│   └── report_purchaseorder_document.xml
├── i18n/
│   ├── es.po
│   └── purchase_order_line_qty_by_packaging.pot
├── README.rst
└── static/description/
    └── Technical_context.md     ← Este fichero
```

---

## Comportamiento esperado

| Situación | Resultado |
|---|---|
| Se elige "Emplaquetado" | `Cantidad de embalaje = 1` y `Cantidad = empaquetado.qty` |
| Se cambia "Cantidad de embalaje" | `Cantidad` se actualiza (`embalaje.qty × cantidad de embalaje`) vía `_compute_product_qty` del núcleo |
| Se cambia "Cantidad" | **`Cantidad de embalaje` NO se modifica** (edición independiente) |
| Se fuerza el cierre de operaciones | Se propaga `product_packaging_qty` a las líneas de movimiento |

---

## Instalación / Actualización

```bash
/opt/odoo18_desarrollo/uv/.venv/bin/python3 \
  /opt/odoo18_desarrollo/odoo/odoo-bin \
  -c /opt/odoo18_desarrollo/config/odoo.conf \
  -d proalpe_dev18 \
  -u purchase_order_line_qty_by_packaging \
  --stop-after-init
```

> Si el servidor de desarrollo está corriendo en `:8018`, añadir `--no-http` para
> evitar el error de puerto en uso.

---

## Notas para IA / desarrollador

- **Campo clave:** `purchase.order.line.product_packaging_qty` — manual (`compute=False`); se
  vincula a `product_qty` únicamente en la dirección `packaging_qty → product_qty` mediante
  el compute del núcleo `_compute_product_qty`.
- **Método clave:** `_onchange_product_qty` — **es un no-op intencionado**. NO restaurar el
  recálculo de `product_packaging_qty` sin confirmar con negocio.
- **Consideración:** el decorador `@api.onchange("product_qty")` se conserva a propósito para
  mantener el sombreado del método homónimo de `sale_picking_return_containers`
  (`avz-sale-addons`). Si se elimina el método, ese otro onchange pasaría a ejecutarse.
- **Compatibilidad:** al redefinir campos del núcleo con `compute=False`, el `_compute_product_qty`
  del núcleo sigue activo sobre `product_qty` (depende de `product_packaging_qty`), por lo que
  la dirección "embalaje → cantidad" no depende de este módulo.

---

## Historial de cambios

| Versión    | Fecha      | Descripción del cambio |
|------------|------------|------------------------|
| 18.0.1.0.0 | —          | Fork de AvanzOSC portado a Odoo 18 (campos manuales + onchanges) |
| 18.0.1.1.0 | 2026-12-10 | **KLO:** neutralizado `_onchange_product_qty` para que "Cantidad" sea editable de forma independiente (no recalcula "Cantidad de embalaje"), alineado con pedidos de venta |
