# Odoo 19 - Automation rule (PRODUCTION) - live since 09.12.2026 16:06
# Name:          IQ – DHL: one label per box
# Model:         Transfer (stock.picking)
# Trigger:       On create and edit · When updating: Status
# Before Update: [("state", "!=", "done")]
# Apply on:      [("state", "=", "done"), ("carrier_id.delivery_type", "=", "dhl_parcel_de"),
#                 ("picking_type_code", "=", "outgoing"), ("carrier_tracking_ref", "=", False)]
# Action:        Execute Code "Create DHL labels per box"
#
# Runs when a DHL delivery becomes Done. With 2+ boxes (packs, or packs + unpacked
# products) it creates one DHL shipment per box with its own weight, using BrowseInfo's
# own functions, and fills the Tracking Reference. Odoo then skips BrowseInfo
# (stock_delivery: send_to_shipper only if carrier_tracking_ref is empty).
# 0 or 1 box: does nothing -> BrowseInfo label as before.
DHL_MAX_KG = 31.5
TARE_KG = 0.25
ENDPOINT = "parcel/de/shipping/v2/orders"

for picking in records:
    carrier = picking.carrier_id
    if (not carrier or carrier.delivery_type != "dhl_parcel_de"
            or picking.picking_type_code != "outgoing" or picking.carrier_tracking_ref):
        continue

    # boxes: one per pack, plus one for products not in a pack
    lines = picking.move_line_ids.filtered(lambda ml: ml.product_id and ml.quantity > 0)
    boxes = []
    for pkg in lines.mapped("result_package_id").sorted("id"):
        boxes.append({"name": pkg.name, "package": pkg,
                      "lines": lines.filtered(lambda ml: ml.result_package_id.id == pkg.id)})
    loose = lines.filtered(lambda ml: not ml.result_package_id)
    if loose:
        boxes.append({"name": "unpacked products", "package": False, "lines": loose})
    if len(boxes) < 2:
        continue  # standard BrowseInfo label

    # weight per box: weight entered at Put in Pack, else products + box
    weights = []
    for box in boxes:
        pkg = box["package"]
        if pkg and pkg.shipping_weight:
            weights.append(pkg.shipping_weight)
        else:
            content = sum((ml.product_id.weight or 0.0) * ml.quantity for ml in box["lines"])
            weights.append(round(content + TARE_KG, 2))
    too_heavy = ["%s: %.2f kg" % (b["name"], w) for b, w in zip(boxes, weights) if w > DHL_MAX_KG]
    if too_heavy:
        raise UserError("%s: DHL allows max. %s kg per parcel.\n%s\nPlease split into more packs (Put in Pack)."
                        % (picking.name, DHL_MAX_KG, "\n".join(too_heavy)))

    request = env["dhl.request"]
    ref_no = picking.sale_id.name if picking.sale_id else picking.name
    delivery_subtotal = sum(l.price_subtotal for l in picking.sale_id.order_line if l.is_delivery) if picking.sale_id else 0.0
    per_box_cost = delivery_subtotal / len(boxes) if delivery_subtotal else 0.0
    all_lines = [ml for ml in picking.move_line_ids if ml.product_id]  # same order BrowseInfo uses for customs

    shipments = []
    for box, weight in zip(boxes, weights):
        # box size from the pack's package type; empty -> BrowseInfo default size
        pkg_type = box["package"].package_type_id if box["package"] else False
        length = pkg_type.packaging_length if pkg_type else 0.0
        width = pkg_type.width if pkg_type else 0.0
        height = pkg_type.height if pkg_type else 0.0
        shipment = request._prepare_shipment_payload(
            carrier=carrier, partner=picking.partner_id, company=picking.company_id,
            weight=weight, length=length, width=width, height=height,
            ref_no=ref_no, picking=picking, shipping_cost=per_box_cost)
        customs = shipment.get("customs")
        if customs and len(customs.get("items", [])) == len(all_lines):
            box_ids = box["lines"].ids
            items = [it for it, ml in zip(customs["items"], all_lines) if ml.id in box_ids]
            if items:
                customs["items"] = items  # non-EU: only this box's products
        shipments.append(shipment)

    lang = (env.lang or "en_US").replace("_", "-")
    payload = {"profile": "STANDARD_GRUPPENPROFIL", "shipments": shipments}
    params = {"printFormat": carrier.label_type, "includeDocs": "include", "combine": "true",
              "mustEncode": "false", "validate": "true"}

    # 1. check all boxes at DHL (no labels created) - stop if DHL refuses any box
    check = request._send_request(carrier, ENDPOINT, method="POST", data=payload, params=params,
                                  headers={"Accept-Language": lang})
    check_items = (check or {}).get("items") or []
    errors = []
    for n in range(len(check_items)):
        it = check_items[n]
        status = (it.get("sstatus") or {}).get("status") or 200
        msgs = [m.get("validationMessage") for m in (it.get("validationMessages") or [])
                if m.get("validationState") == "Error" and m.get("validationMessage")]
        if status >= 400 or msgs:
            box_name = boxes[n]["name"] if n < len(boxes) else str(n + 1)
            errors.append("%s: %s" % (box_name, "; ".join(msgs) or status))
    if errors:
        raise UserError("DHL refused %s - no label was created:\n%s" % (picking.name, "\n".join(errors)))

    # 2. create all labels in one request
    params["validate"] = "false"
    response = request._send_request(carrier, ENDPOINT, method="POST", data=payload, params=params,
                                     headers={"Accept-Language": lang})
    items = (response or {}).get("items") or []
    if len(items) != len(boxes) or not all(i.get("shipmentNo") and (i.get("label") or {}).get("b64") for i in items):
        raise UserError("Unexpected DHL response for %s: %s" % (picking.name, response))

    att_ids = []
    summary = []
    for box, weight, item in zip(boxes, weights, items):
        tracking = item["shipmentNo"]
        att = env["ir.attachment"].create({
            "name": "Label_%s.%s" % (tracking, (item["label"].get("fileFormat") or "PDF").lower()),
            "type": "binary",
            "datas": item["label"]["b64"],
            "res_model": "stock.picking",
            "res_id": picking.id,
            "mimetype": "application/pdf",
            "description": "System generated DHL Label (%s)" % box["name"],
        })
        att_ids.append(att.id)
        summary.append("%s (%.2f kg): %s" % (box["name"], weight, tracking))

    picking.write({"carrier_tracking_ref": items[0]["shipmentNo"], "carrier_price": delivery_subtotal})
    picking.message_post(
        body="IQ DHL: %s parcels - %s. Tracking Reference = first parcel." % (len(boxes), " | ".join(summary)),
        attachment_ids=att_ids)
