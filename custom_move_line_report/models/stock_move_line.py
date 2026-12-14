# Copyright 2023 Berezi Amubieta - AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    # Estos campos se calculan al vuelo. No se almacenan para evitar que la
    # instalación tenga que recalcularlos sobre todos los stock.move.line.
    egg = fields.Boolean(string="Egg", related="product_id.egg")
    batch_location_id = fields.Many2one(
        string="Mother Location",
        comodel_name="stock.location",
        related="batch_id.location_id",
    )
    batch_category_type_id = fields.Many2one(
        string="Batch Section",
        comodel_name="category.type",
        related="batch_location_id.type_id",
    )
    product_category_type_id = fields.Many2one(
        string="Product Category Section",
        comodel_name="category.type",
        related="product_category_id.type_id",
    )
    show_in_report = fields.Boolean(
        string="Show in Report", related="picking_id.show_in_report"
    )
    # Este campo sí se almacena porque sale_type es company_dependent y no se
    # puede resolver con un JOIN directo en SQL: se calcula vía ORM con la
    # compañía correcta y se guarda en la columna para poder usarla en la vista
    # materializada del informe.
    contact_sale_type_id = fields.Many2one(
        comodel_name="sale.order.type",
        compute="_compute_contact_sale_type_id",
        store=True,
    )

    @api.depends("company_id", "picking_partner_id")
    def _compute_contact_sale_type_id(self):
        for line in self:
            partner = line.picking_partner_id
            if partner:
                sale_type = partner.with_company(line.company_id).sale_type
                if sale_type:
                    line.contact_sale_type_id = sale_type.id
