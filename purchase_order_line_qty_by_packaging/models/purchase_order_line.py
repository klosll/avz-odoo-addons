# Copyright 2023 Alfredo de la Fuente - AvanzOSC
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html
from odoo import api, fields, models


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    product_packaging_id = fields.Many2one(compute=False, precompute=False)
    product_packaging_qty = fields.Float(
        compute=False, precompute=False, string="Pack. Quantity"
    )

    @api.onchange("product_packaging_id")
    def _onchange_product_packaging_id(self):
        if self.product_packaging_id:
            self.product_packaging_qty = 1
            self.product_qty = self.product_packaging_id.qty
        else:
            self.product_packaging_qty = 0
            self.product_qty = 1

    @api.onchange("product_qty")
    def _onchange_product_qty(self):
        # KLO: no se recalcula product_packaging_qty al modificar product_qty.
        # Así la columna "Cantidad" es editable de forma independiente, alineado
        # con el comportamiento de los pedidos de venta. La dirección inversa
        # (product_packaging_qty -> product_qty) sigue gestionada por el compute
        # _compute_product_qty del núcleo de purchase.
        return

    @api.onchange("product_id")
    def onchange_product_id(self):
        res = super().onchange_product_id()
        if self.product_id and self.product_id.packaging_ids:
            packagings = self.product_id.packaging_ids.filtered(lambda x: x.purchase)
            if packagings:
                self.product_packaging_id = packagings[0].id
        return res

    def _prepare_stock_move_vals(self, picking, price_unit, product_qty, product_uom):
        res = super()._prepare_stock_move_vals(
            picking, price_unit, product_qty, product_uom
        )
        if self.product_packaging_id:
            res.update(
                {
                    "product_packaging_id": self.product_packaging_id.id,
                }
            )
        return res
