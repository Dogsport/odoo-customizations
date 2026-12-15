# =====================================================================
# Scheduled Action: "IQ – Generate invoice PDFs (no send)"
# Odoo 19 · Model: Journal Entry (account.move) · Every 1 hour · Active
# Live in production since 15.12.2026 (tested in staging first)
#
# What it does:
#   Posted customer invoices / credit notes (from START_DATE) that have
#   no (valid) PDF get their PDF generated and attached.
#   - no email is sent, "Sent" (is_move_sent) is not touched
#   - PDF saved as a normal attachment, like the emailed RE_2026_xxxxx.pdf
#   - our PDFs are marked with description "IQ auto PDF"
#   - PDFs marked "IQ auto PDF (outdated)" do NOT count as a PDF
# =====================================================================

START_DATE = "2026-10-01"
BATCH = 50

Attachment = env["ir.attachment"]

# invoices that already have a valid PDF (emailed PDF or our auto PDF, not outdated ones)
pdf_atts = Attachment.search([
    ("res_model", "=", "account.move"),
    ("mimetype", "=", "application/pdf"),
    ("description", "!=", "IQ auto PDF (outdated)"),
    "|", ("res_field", "=", False), ("res_field", "!=", False),
])
done_ids = list(set(pdf_atts.mapped("res_id")))

domain = [
    ("move_type", "in", ["out_invoice", "out_refund"]),
    ("state", "=", "posted"),
    ("invoice_date", ">=", START_DATE),
    ("id", "not in", done_ids),
]
remaining = env["account.move"].search_count(domain)
log("Invoices without PDF before this run: %s" % remaining)

moves = env["account.move"].search(domain, order="invoice_date asc, id asc", limit=BATCH)

ok = []
failed = []
for move in moves:
    try:
        pdf = env["ir.actions.report"]._render_qweb_pdf("account.account_invoices", move.ids)[0]
        att = Attachment.create({
            "name": (move.name or "INV").replace("/", "_") + ".pdf",
            "raw": pdf,
            "mimetype": "application/pdf",
            "res_model": "account.move",
            "res_id": move.id,
            "description": "IQ auto PDF",
        })
        if not move.message_main_attachment_id:
            move.write({"message_main_attachment_id": att.id})
        ok.append(move.name)
    except Exception as e:
        failed.append("%s: %s" % (move.name, e))

log("Invoice PDFs created (%s): %s" % (len(ok), ", ".join(ok)))
if failed:
    log("Invoice PDFs FAILED: %s" % " | ".join(failed), level="warning")
