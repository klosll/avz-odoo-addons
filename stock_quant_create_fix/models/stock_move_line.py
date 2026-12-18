# Copyright 2026 Lucía Echeverría - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import _, api, models
from odoo.exceptions import UserError


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    @api.onchange("lot_id")
    def _onchange_lot_id_zero_qty(self):
        for line in self:
            # Evita evaluar tracking cuando no hay producto seleccionado.
            if (
                line.product_id
                and not line.lot_id
                and line.product_id.tracking != "none"
                and line.picking_id.state == "done"
            ):
                line.quantity = 0

    @api.onchange("quantity")
    def _onchange_quantity_require_lot(self):
        for line in self:
            # No aplicar en líneas nuevas (sin ID real en BD) ni sin producto seleccionado.
            if not line._origin.id or not line.product_id:
                continue
            if (
                line.quantity > 0
                and not line.lot_id
                and line.product_id.tracking != "none"
                and line.picking_id.state == "done"
            ):
                # No se asigna quantity aquí: el raise aborta el RPC y la asignación no tendría efecto.
                raise UserError(
                    _(
                        "You must set a lot/serial number on line '%s' before"
                        " changing the quantity."
                    )
                    % line.product_id.display_name
                )
