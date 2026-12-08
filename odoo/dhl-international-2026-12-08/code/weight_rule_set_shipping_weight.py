# Odoo 19 - Automation rule (PRODUCTION) - live since 08.12.2026
# Name:          IQ – DHL International: set shipping weight
# Model:         Transfer (stock.picking)
# Trigger:       On create and edit
# When updating: Carrier, Type of Operation, Status
# Apply on:
#   [("carrier_id.delivery_type", "=", "dhl_parcel_de"),
#    ("carrier_id.name", "ilike", "International"),
#    ("picking_type_code", "=", "outgoing"),
#    ("state", "not in", ["done", "cancel"])]
# Action:        Execute Code "Set shipping weight"
#
# Why: DHL rejects non-EU parcels when the parcel weight is smaller than the
# customs (CN23) weight ("details.weight: The weight is smaller than the one
# given in the CN23 form"). Weight on the delivery can be stale (computed when
# the order came in; product weight changed later) and never includes the box.
# Effect: line weights refreshed from the current product weight;
# Weight for shipping = products + box, only raised, never lowered; chatter note.

TARE = 0.25  # weight of the box in kg

for picking in records:
    if picking.state in ("done", "cancel"):
        continue
    content = 0.0
    for move in picking.move_ids:
        if move.state == "cancel":
            continue
        w = (move.product_id.weight or 0.0) * move.product_qty
        content += w
        # refresh old line weight (e.g. 1.46 -> 1.66 after a product weight change)
        if round(move.weight or 0.0, 3) != round(w, 3):
            move.write({"weight": w})
    if not content:
        continue
    target = round(content + TARE, 2)
    if not picking.shipping_weight or picking.shipping_weight < target:
        picking.write({"shipping_weight": target})
        picking.message_post(
            body="IQ: Weight for shipping set to %.2f kg (products %.2f kg + box %.2f kg)."
                 % (target, content, TARE))
