# =========================================================
# PAYPAL INCOMING PAYMENT RECONCILIATION WORKER
#
# Server action: WORKER - PayPal Incoming Reconciliation
# Model: account.bank.statement.line
#
# This worker processes exactly one positive PayPal bank
# transaction.
#
# Two ways to find the matching order / invoice / payment:
#
# A. NORMAL MATCH (as before)
#    The Shopify/PayPal Payment ID from the bank label is
#    found in the Emipro queue JSON -> one Shopify order ->
#    one invoice -> one PayPal payment.
#
# B. BACKUP MATCH (new, approved by Patricia 13 Dec 2026)
#    Used only when NO Emipro queue record contains the
#    Payment ID. A line is matched only if there is EXACTLY
#    ONE open inbound PayPal payment with:
#      - the same amount as the bank line
#      - a date within BACKUP_DATE_TOLERANCE_DAYS days
#      - a customer email equal to the email in the bank label
#      - exactly one posted customer invoice "In Payment"
#        with the same amount
#      - exactly one sale order with Shopify gateway "paypal"
#    0 or 2+ candidates -> nothing is changed.
#    Every payment matched this way gets an internal note
#    in its chatter, so these cases can be found in the
#    weekly check.
#
# After A or B, the same final checks and the same
# reconciliation run for both.
#
# This worker intentionally does not process:
# - refunds, fees, withdrawals, reversals, chargebacks
# - partial payments, multi-invoice payments
# - foreign-currency differences
# - ambiguous matches
# =========================================================


# ---------------------------------------------------------
# 0. Configuration
# ---------------------------------------------------------

CUSTOM_FIELD_NAME = "x_studio_shopify_payment_id"

# Normal match: max days between bank line and payment
DATE_TOLERANCE_DAYS = 7

# Backup match on/off and its stricter date window
BACKUP_MATCH_ENABLED = True
BACKUP_DATE_TOLERANCE_DAYS = 2

# Text that starts every backup-match note (search for it
# in Discuss / chatter for the weekly check)
BACKUP_NOTE_TITLE = "PayPal backup match"


# ---------------------------------------------------------
# 1. Validate selected record
# ---------------------------------------------------------

if not records or len(records) != 1:
    raise UserError(
        "Please select exactly one PayPal bank transaction."
    )

bank_line = records[0]

BankLine = env["account.bank.statement.line"]
Payment = env["account.payment"]
QueueLine = env["shopify.order.data.queue.line.ept"]
SaleOrder = env["sale.order"]
Move = env["account.move"]
MoveLine = env["account.move.line"]


# ---------------------------------------------------------
# 2. Confirm custom field exists
# ---------------------------------------------------------

if CUSTOM_FIELD_NAME not in Payment._fields:
    raise UserError(
        "The Shopify Payment ID field does not exist on "
        "account.payment.\n\nExpected technical field:\n%s"
        % CUSTOM_FIELD_NAME
    )


# ---------------------------------------------------------
# 3. Validate bank transaction
# ---------------------------------------------------------

if bank_line.amount <= 0:
    raise UserError(
        "This worker only supports positive incoming "
        "PayPal customer payments."
    )

if bank_line.is_reconciled:
    raise UserError(
        "This bank transaction is already reconciled."
    )

journal_text = "%s %s" % (
    bank_line.journal_id.name or "",
    bank_line.journal_id.code or "",
)

if "paypal" not in journal_text.lower():
    raise UserError(
        "The selected bank transaction is not from the PayPal "
        "journal.\n\nJournal: %s"
        % bank_line.journal_id.display_name
    )

original_label = (bank_line.payment_ref or "").strip()

if not original_label:
    raise UserError(
        "The selected bank transaction has no payment reference."
    )

lower_label = original_label.lower()

excluded_terms = [
    "refund",
    "refunded",
    "chargeback",
    "dispute",
    "withdrawal",
    "money transfer",
    "currency conversion",
    "reversal",
    "fee",
    "fees",
    "rückerstattung",
    "erstattung",
    "gebühr",
]

for excluded_term in excluded_terms:
    if excluded_term in lower_label:
        raise UserError(
            "This transaction is excluded from incoming-payment "
            "reconciliation.\n\nDetected term: %s\nBank label: %s"
            % (excluded_term, original_label)
        )

bank_currency = (
    bank_line.currency_id
    or bank_line.company_id.currency_id
)


# ---------------------------------------------------------
# 4. Extract Payment ID and email from bank label
# ---------------------------------------------------------

parts = (
    original_label
    .replace("|", " ")
    .replace("(", " ")
    .replace(")", " ")
    .replace(";", " ")
    .replace(",", " ")
    .split()
)

bank_payment_id = ""
bank_email = ""

for part in parts:
    token = part.strip()

    if (
        not bank_payment_id
        and token.isalnum()
        and len(token) >= 20
        and len(token) <= 40
    ):
        bank_payment_id = token

if not bank_payment_id:
    raise UserError(
        "No Shopify/PayPal Payment ID was found in the bank "
        "transaction label.\n\nBank label:\n%s"
        % original_label
    )

# The customer email can be in the label, in the bank
# partner name or in the account number field.
email_source_text = " ".join([
    original_label,
    bank_line.partner_name or "",
    bank_line.account_number or "",
])

for part in (
    email_source_text
    .replace("|", " ")
    .replace("(", " ")
    .replace(")", " ")
    .replace(";", " ")
    .replace(",", " ")
    .replace("<", " ")
    .replace(">", " ")
    .split()
):
    token = part.strip().strip(".")

    if "@" in token and "." in token.split("@")[-1]:
        bank_email = token.lower()
        break


# ---------------------------------------------------------
# 5. Check duplicate bank imports
# ---------------------------------------------------------

duplicate_bank_lines = BankLine.search([
    ("company_id", "=", bank_line.company_id.id),
    ("journal_id", "=", bank_line.journal_id.id),
    ("id", "!=", bank_line.id),
    ("amount", "=", bank_line.amount),
    ("amount", ">", 0),
    ("is_reconciled", "=", True),
    ("payment_ref", "ilike", bank_payment_id),
], limit=3)

if duplicate_bank_lines:
    raise UserError(
        "Possible duplicate PayPal bank transaction found.\n\n"
        "Current bank transaction: %s\nPayment ID: %s\n"
        "Amount: %s\nAlready reconciled transaction(s): %s\n\n"
        "Nothing has been changed."
        % (
            bank_line.display_name,
            bank_payment_id,
            bank_line.amount,
            ", ".join(duplicate_bank_lines.mapped("display_name")),
        )
    )


# ---------------------------------------------------------
# 6. Find Emipro queue records
# ---------------------------------------------------------

queue_lines = QueueLine.search([
    ("order_data", "ilike", bank_payment_id),
], order="write_date desc, id desc", limit=50)

# Test switch (only used from the router on staging):
# pretend there is no queue data to test the backup match.
if env.context.get("paypal_force_backup_match"):
    queue_lines = QueueLine.browse([])

match_method = ""
queue_ids_for_log = []
backup_details = ""

sale_order = SaleOrder.browse([])
invoice = Move.browse([])
payment = Payment.browse([])


# =========================================================
# 7A. NORMAL MATCH - via Emipro queue data
# =========================================================

if queue_lines:

    match_method = "Normal"

    payment_id_markers = [
        '"payment_id": "',
        '"payment_id":"',
    ]

    queue_payment_ids = []
    queue_order_names = []

    for queue_line in queue_lines:
        raw_data = queue_line.order_data or ""

        if bank_payment_id not in raw_data:
            continue

        queue_ids_for_log.append(str(queue_line.id))

        for marker in payment_id_markers:
            position = 0

            while True:
                marker_position = raw_data.find(marker, position)

                if marker_position < 0:
                    break

                value_start = marker_position + len(marker)
                value_end = raw_data.find('"', value_start)

                if value_end < 0:
                    break

                found_payment_id = raw_data[
                    value_start:value_end
                ].strip()

                if (
                    found_payment_id
                    and found_payment_id not in queue_payment_ids
                ):
                    queue_payment_ids.append(found_payment_id)

                position = value_end + 1

        queue_order_name = str(queue_line.display_name or "").strip()

        if not queue_order_name.startswith("#IQD-"):
            queue_order_name = ""

        if not queue_order_name:
            order_position = raw_data.find('"name": "#IQD-')

            if order_position < 0:
                order_position = raw_data.find('"name":"#IQD-')

            if order_position >= 0:
                order_start = raw_data.find("#IQD-", order_position)

                if order_start >= 0:
                    order_end = raw_data.find('"', order_start)

                    if order_end > order_start:
                        queue_order_name = raw_data[
                            order_start:order_end
                        ].strip()

        if (
            queue_order_name
            and queue_order_name not in queue_order_names
        ):
            queue_order_names.append(queue_order_name)

    if bank_payment_id not in queue_payment_ids:
        raise UserError(
            "The Payment ID from the bank transaction was not "
            "found as a payment_id in the Emipro JSON.\n\n"
            "Bank Payment ID: %s\nPayment IDs found:\n%s\n\n"
            "Nothing has been changed."
            % (
                bank_payment_id,
                "\n".join(queue_payment_ids) or "None",
            )
        )

    if len(queue_order_names) != 1:
        raise UserError(
            "Unsafe result: expected exactly one Shopify order, "
            "but found %s.\n\nOrders:\n%s\n\nNothing has been "
            "changed."
            % (
                len(queue_order_names),
                "\n".join(queue_order_names) or "None",
            )
        )

    shopify_order_name = queue_order_names[0]

    sale_orders = SaleOrder.search([
        ("company_id", "=", bank_line.company_id.id),
        ("name", "=", shopify_order_name),
    ], limit=3)

    if len(sale_orders) != 1:
        raise UserError(
            "Expected exactly one Odoo sale order for %s, but "
            "found %s.\n\nNothing has been changed."
            % (shopify_order_name, len(sale_orders))
        )

    sale_order = sale_orders[0]

    # Shopify Order ID must appear in the queue JSON
    shopify_order_id = ""

    if "shopify_order_id" in sale_order._fields:
        shopify_order_id = str(
            sale_order.shopify_order_id or ""
        ).strip()

    if shopify_order_id:
        order_id_found = False

        for queue_line in queue_lines:
            raw_data = queue_line.order_data or ""

            if (
                ('"id": %s' % shopify_order_id) in raw_data
                or ('"id":%s' % shopify_order_id) in raw_data
            ):
                order_id_found = True
                break

        if not order_id_found:
            raise UserError(
                "The Shopify Order ID stored on the Odoo sale "
                "order was not found in the Emipro queue JSON.\n\n"
                "Order: %s\nShopify Order ID: %s\n\n"
                "Nothing has been changed."
                % (sale_order.display_name, shopify_order_id)
            )

    # Exactly one posted customer invoice "In Payment"
    posted_invoice_ids = []

    for sale_invoice in sale_order.invoice_ids:
        if (
            sale_invoice.move_type == "out_invoice"
            and sale_invoice.state == "posted"
            and sale_invoice.payment_state == "in_payment"
        ):
            posted_invoice_ids.append(sale_invoice.id)

    invoices = Move.browse(posted_invoice_ids)

    if len(invoices) != 1:
        raise UserError(
            "Expected exactly one posted customer invoice in "
            "payment for order %s, but found %s.\n\n"
            "Nothing has been changed."
            % (sale_order.display_name, len(invoices))
        )

    invoice = invoices[0]

    # Exactly one linked inbound PayPal payment
    payment_candidates = Payment.search([
        ("company_id", "=", bank_line.company_id.id),
        ("journal_id", "=", bank_line.journal_id.id),
        ("payment_type", "=", "inbound"),
        ("partner_type", "=", "customer"),
        ("state", "in", ["in_process", "paid"]),
        ("invoice_ids", "in", [invoice.id]),
    ], limit=20)

    safe_payment_ids = []

    for candidate in payment_candidates:
        current_payment_id = (
            candidate[CUSTOM_FIELD_NAME] or ""
        ).strip()

        date_ok = False

        if bank_line.date and candidate.date:
            date_ok = (
                abs((bank_line.date - candidate.date).days)
                <= DATE_TOLERANCE_DAYS
            )

        if (
            candidate.currency_id == bank_currency
            and bank_currency.is_zero(
                candidate.amount - bank_line.amount
            )
            and candidate.partner_id.commercial_partner_id
            == invoice.partner_id.commercial_partner_id
            and invoice in candidate.invoice_ids
            and not candidate.is_matched
            and (
                not current_payment_id
                or current_payment_id == bank_payment_id
            )
            and date_ok
        ):
            safe_payment_ids.append(candidate.id)

    safe_payments = Payment.browse(safe_payment_ids)

    if len(safe_payments) != 1:
        raise UserError(
            "Expected exactly one safe inbound PayPal payment, "
            "but found %s.\n\nOrder: %s\nInvoice: %s\n"
            "Amount: %s %s\nPayment ID: %s\n\n"
            "Nothing has been changed."
            % (
                len(safe_payments),
                sale_order.display_name,
                invoice.display_name,
                bank_line.amount,
                bank_currency.name,
                bank_payment_id,
            )
        )

    payment = safe_payments[0]


# =========================================================
# 7B. BACKUP MATCH - no Emipro queue data
# =========================================================

else:

    if not BACKUP_MATCH_ENABLED:
        raise UserError(
            "No Emipro queue record contains this Payment ID "
            "and the backup match is switched off.\n\n"
            "Payment ID: %s" % bank_payment_id
        )

    match_method = "Backup"

    if not bank_email:
        raise UserError(
            "Backup match not possible: no customer email found "
            "in the bank label.\n\nBank label:\n%s\n\n"
            "Nothing has been changed." % original_label
        )

    if not bank_line.date:
        raise UserError(
            "Backup match not possible: bank line has no date."
        )

    date_from = bank_line.date - datetime.timedelta(
        days=BACKUP_DATE_TOLERANCE_DAYS
    )
    date_to = bank_line.date + datetime.timedelta(
        days=BACKUP_DATE_TOLERANCE_DAYS
    )

    payment_candidates = Payment.search([
        ("company_id", "=", bank_line.company_id.id),
        ("journal_id", "=", bank_line.journal_id.id),
        ("payment_type", "=", "inbound"),
        ("partner_type", "=", "customer"),
        ("state", "in", ["in_process", "paid"]),
        ("date", ">=", date_from),
        ("date", "<=", date_to),
    ], limit=500)

    backup_candidates = []

    for candidate in payment_candidates:

        # Same amount and currency
        if not (
            candidate.currency_id == bank_currency
            and bank_currency.is_zero(
                candidate.amount - bank_line.amount
            )
        ):
            continue

        # Still open
        if candidate.is_matched:
            continue

        # No other Payment ID stored yet
        current_payment_id = (
            candidate[CUSTOM_FIELD_NAME] or ""
        ).strip()

        if current_payment_id and current_payment_id != bank_payment_id:
            continue

        # Customer email must equal the email in the bank label
        candidate_emails = []

        for partner in (
            candidate.partner_id
            | candidate.partner_id.commercial_partner_id
        ):
            partner_email = (partner.email or "").strip().lower()

            if partner_email:
                candidate_emails.append(partner_email)

        if bank_email not in candidate_emails:
            continue

        # Exactly one linked invoice: posted, "In Payment",
        # same amount
        linked_invoices = candidate.invoice_ids.filtered(
            lambda move: move.move_type == "out_invoice"
        )

        if len(linked_invoices) != 1:
            continue

        candidate_invoice = linked_invoices[0]

        if not (
            candidate_invoice.state == "posted"
            and candidate_invoice.payment_state == "in_payment"
            and candidate_invoice.currency_id == bank_currency
            and bank_currency.is_zero(
                candidate_invoice.amount_total - bank_line.amount
            )
        ):
            continue

        # Exactly one sale order, Shopify gateway "paypal"
        candidate_orders = (
            candidate_invoice.invoice_line_ids
            .mapped("sale_line_ids")
            .mapped("order_id")
        )

        if len(candidate_orders) != 1:
            continue

        candidate_order = candidate_orders[0]

        if "shopify_payment_gateway_id" not in candidate_order._fields:
            continue

        gateway = candidate_order.shopify_payment_gateway_id

        if (
            not gateway
            or "paypal" not in (gateway.display_name or "").lower()
        ):
            continue

        backup_candidates.append(
            (candidate, candidate_invoice, candidate_order)
        )

    if len(backup_candidates) != 1:
        raise UserError(
            "Backup match: expected exactly one open PayPal "
            "payment with the same amount, customer email %s and "
            "a date within %s days, but found %s.\n\n"
            "Bank line: %s\nAmount: %s %s\n\n"
            "Nothing has been changed."
            % (
                bank_email,
                BACKUP_DATE_TOLERANCE_DAYS,
                len(backup_candidates),
                bank_line.display_name,
                bank_line.amount,
                bank_currency.name,
            )
        )

    payment = backup_candidates[0][0]
    invoice = backup_candidates[0][1]
    sale_order = backup_candidates[0][2]

    backup_details = (
        "Bank line %s (%s, %s %s) was matched without Emipro "
        "queue data. Rule: exactly one open PayPal payment with "
        "the same amount, customer email %s, date difference %s "
        "day(s), invoice %s \"In Payment\", order %s with gateway "
        "paypal. PayPal Payment ID: %s."
        % (
            bank_line.display_name,
            bank_line.date,
            bank_line.amount,
            bank_currency.name,
            bank_email,
            abs((bank_line.date - payment.date).days),
            invoice.display_name,
            sale_order.display_name,
            bank_payment_id,
        )
    )


# =========================================================
# 8. COMMON CHECKS (normal and backup)
# =========================================================

# Order gateway must be PayPal
if "shopify_payment_gateway_id" not in sale_order._fields:
    raise UserError(
        "The Shopify payment-gateway field does not exist on "
        "sale.order."
    )

gateway = sale_order.shopify_payment_gateway_id

if (
    not gateway
    or "paypal" not in (gateway.display_name or "").lower()
):
    raise UserError(
        "The linked Shopify order is not marked as PayPal.\n\n"
        "Order: %s\nGateway: %s"
        % (
            sale_order.display_name,
            gateway.display_name if gateway else "-",
        )
    )

# Invoice checks
if not (
    invoice.currency_id == bank_currency
    and bank_currency.is_zero(
        invoice.amount_total - bank_line.amount
    )
    and invoice.company_id == bank_line.company_id
):
    raise UserError(
        "The customer invoice failed the safety checks.\n\n"
        "Invoice: %s\n\nNothing has been changed."
        % invoice.display_name
    )

# Payment checks
if not (
    payment.currency_id == bank_currency
    and bank_currency.is_zero(payment.amount - bank_line.amount)
    and payment.partner_id.commercial_partner_id
    == invoice.partner_id.commercial_partner_id
    and payment.company_id == bank_line.company_id
    and sale_order.currency_id == bank_currency
    and bank_currency.is_zero(
        sale_order.amount_total - bank_line.amount
    )
):
    raise UserError(
        "The incoming payment failed the final safety checks.\n\n"
        "Payment: %s\nOrder: %s\n\nNothing has been changed."
        % (payment.display_name, sale_order.display_name)
    )

# Payment ID uniqueness
existing_payment_id = (payment[CUSTOM_FIELD_NAME] or "").strip()

if existing_payment_id and existing_payment_id != bank_payment_id:
    raise UserError(
        "The Odoo payment already contains a different Shopify "
        "Payment ID.\n\nPayment: %s\nCurrent ID: %s\n"
        "Expected ID: %s\n\nNothing has been changed."
        % (payment.display_name, existing_payment_id, bank_payment_id)
    )

other_payments = Payment.search([
    (CUSTOM_FIELD_NAME, "=", bank_payment_id),
    ("id", "!=", payment.id),
], limit=3)

if other_payments:
    raise UserError(
        "This Shopify Payment ID is already stored on another "
        "Odoo payment.\n\nPayment ID: %s\nOther payment(s): %s\n\n"
        "Nothing has been changed."
        % (
            bank_payment_id,
            ", ".join(other_payments.mapped("display_name")),
        )
    )

# Outstanding account
outstanding_account = payment.outstanding_account_id

if not outstanding_account:
    raise UserError("The Odoo payment has no outstanding account.")

if not outstanding_account.reconcile:
    raise UserError(
        "The outstanding account does not allow reconciliation."
        "\n\nAccount: %s" % outstanding_account.display_name
    )

if not payment.move_id:
    raise UserError(
        "Payment %s has no journal entry." % payment.display_name
    )

# Open payment clearing line
payment_lines = payment.move_id.line_ids.filtered(
    lambda line: line.account_id == outstanding_account
    and not line.reconciled
)

if len(payment_lines) != 1:
    raise UserError(
        "Expected exactly one open payment clearing line, but "
        "found %s.\n\nPayment: %s"
        % (len(payment_lines), payment.display_name)
    )

payment_line = payment_lines[0]

# Bank suspense line
liquidity_lines, suspense_lines, other_lines = (
    bank_line
    .with_context(skip_account_move_synchronization=True)
    ._seek_for_lines()
)

if len(suspense_lines) != 1:
    raise UserError(
        "Expected exactly one bank suspense line, but found %s."
        "\n\nBank transaction: %s"
        % (len(suspense_lines), bank_line.display_name)
    )

suspense_line = suspense_lines[0]

company_currency = bank_line.company_id.currency_id

if not company_currency.is_zero(
    suspense_line.balance + payment_line.balance
):
    raise UserError(
        "The bank suspense line and payment clearing line do not "
        "balance.\n\nBank suspense: %s %s\nPayment clearing: %s %s"
        "\n\nNothing has been changed."
        % (
            suspense_line.balance,
            company_currency.name,
            payment_line.balance,
            company_currency.name,
        )
    )


# =========================================================
# ALL CHECKS PASSED - CHANGES START HERE
# =========================================================

# Store Shopify Payment ID
id_was_stored = False

if not existing_payment_id:
    payment.write({CUSTOM_FIELD_NAME: bank_payment_id})
    id_was_stored = True

# Format bank transaction label
customer_name = (
    payment.partner_id.name
    or bank_line.partner_name
    or ""
).strip()

new_payment_ref = "%s | %s" % (sale_order.name, bank_payment_id)

if customer_name:
    new_payment_ref = "%s | %s" % (new_payment_ref, customer_name)

label_was_updated = False

if original_label != new_payment_ref:
    bank_line.write({"payment_ref": new_payment_ref})
    label_was_updated = True

# Move bank suspense line and reconcile
suspense_line.with_context(
    skip_account_move_synchronization=True
).write({
    "account_id": outstanding_account.id,
    "partner_id": payment.partner_id.id,
    "name": bank_payment_id,
})

(suspense_line + payment_line).reconcile()

# Confirm final accounting state
if not payment.is_matched:
    raise UserError(
        "Reconciled, but payment %s is not marked as matched."
        % payment.display_name
    )

if invoice.payment_state != "paid":
    raise UserError(
        "Reconciled, but invoice %s is not Paid.\n\n"
        "Current payment state: %s"
        % (invoice.display_name, invoice.payment_state)
    )

if not bank_line.is_reconciled:
    raise UserError(
        "Reconciled, but bank transaction %s is not marked as "
        "reconciled." % bank_line.display_name
    )

# Internal note on the payment for backup matches
# (part of the same transaction: if anything above fails,
# the note is rolled back too)
if match_method == "Backup":
    payment.message_post(
        body="%s: %s" % (BACKUP_NOTE_TITLE, backup_details),
        message_type="comment",
        subtype_xmlid="mail.mt_note",
    )


# ---------------------------------------------------------
# Audit log
# ---------------------------------------------------------

log(
    (
        "PAYPAL AUTO SUCCESS | "
        "Type=Incoming | "
        "Match=%s | "
        "Order=%s | "
        "Invoice=%s | "
        "Payment=%s | "
        "Bank=%s | "
        "Customer=%s | "
        "Amount=%s %s | "
        "Payment ID=%s | "
        "Queue IDs=%s | "
        "ID stored=%s | "
        "Label updated=%s"
    )
    % (
        match_method,
        sale_order.display_name,
        invoice.display_name,
        payment.display_name,
        bank_line.display_name,
        payment.partner_id.display_name or "-",
        payment.amount,
        payment.currency_id.name,
        bank_payment_id,
        ", ".join(queue_ids_for_log) or "-",
        id_was_stored,
        label_was_updated,
    ),
    level="info",
)


# ---------------------------------------------------------
# Success notification (only visible on manual run)
# ---------------------------------------------------------

action = {
    "type": "ir.actions.client",
    "tag": "display_notification",
    "params": {
        "title": "PayPal reconciliation completed (%s match)"
        % match_method,
        "message": (
            "Bank transaction %s was matched with payment %s "
            "and invoice %s."
            % (
                bank_line.display_name,
                payment.display_name,
                invoice.display_name,
            )
        ),
        "type": "success",
        "sticky": True,
    },
}
