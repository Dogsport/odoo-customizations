# =====================================================================
# Automation Rule: "IQ – Mark auto PDF outdated when invoice is reset to draft"
# Odoo 19 · Model: Journal Entry (account.move)
# Trigger: On create and edit · When updating: Status (+ Type)
# Before Update Domain: [("state", "=", "posted")]
# Apply on: [("state", "=", "draft"), ("move_type", "in", ["out_invoice", "out_refund"])]
# Action: Execute Code
# Live in production since 15.12.2026
#
# Why not delete: the audit trail (GoBD) blocks deleting attachments of
# posted invoices ("You cannot remove parts of a restricted audit trail").
# So the old auto PDF is kept, renamed ..._OUTDATED.pdf, and the hourly
# job creates a new PDF after the invoice is posted again.
# =====================================================================

for move in records:
    atts = env["ir.attachment"].search([
        ("res_model", "=", "account.move"),
        ("res_id", "=", move.id),
        ("description", "=", "IQ auto PDF"),
    ])
    if not atts:
        continue
    names = ", ".join(atts.mapped("name"))
    try:
        if move.message_main_attachment_id in atts:
            move.write({"message_main_attachment_id": False})
        for att in atts:
            att.write({
                "name": att.name.replace(".pdf", "_OUTDATED.pdf"),
                "description": "IQ auto PDF (outdated)",
            })
        move.message_post(body="Auto PDF %s marked as OUTDATED because the invoice was reset to draft. "
                               "A new PDF will be created after posting." % names)
    except Exception as e:
        move.message_post(body="Could not mark auto PDF %s as outdated: %s" % (names, e))
