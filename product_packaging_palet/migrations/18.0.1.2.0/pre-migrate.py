# Copyright 2026 AvanzOSC
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo.tools.sql import SQL, column_exists


def migrate(cr, version):
    # HT02687: en v14 palet_id apuntaba a stock.package.type, pero en v18
    # apunta a product.packaging. Las referencias antiguas quedan colgantes.
    # Se anulan en pre-migración, antes de que Odoo cree las nuevas claves
    # foráneas, y solo si no existe el product.packaging referenciado.
    for table in ("product_packaging", "sale_order_line", "stock_move_line"):
        if not column_exists(cr, table, "palet_id"):
            continue
        cr.execute(
            SQL(
                """
                UPDATE %(table)s AS target
                   SET palet_id = NULL
                 WHERE target.palet_id IS NOT NULL
                   AND NOT EXISTS (
                       SELECT 1
                         FROM product_packaging AS pp
                        WHERE pp.id = target.palet_id
                   )
                """,
                table=SQL.identifier(table),
            )
        )
