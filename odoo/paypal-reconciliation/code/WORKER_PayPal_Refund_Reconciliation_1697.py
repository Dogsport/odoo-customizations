# =========================================================
# PAYPAL REFUND RECONCILIATION WORKER
#
# Server action: WORKER - PayPal Refund Reconciliation (ID 1697)
# Model: account.bank.statement.line
#
# This worker processes exactly ONE negative PayPal bank
# transaction (a customer refund). It does NOT search for
# other lines and does NOT call any other server action.
#
# Flow:
# 1. Validate the bank transaction (negative, PayPal, "refund").
# 2. Extract the Shopify/PayPal reference ID from the label.
# 3. Find Emipro queue JSON records containing that ID.
# 4. Identify exactly one Shopify order -> one Odoo sale order.
# 5. Find exactly one posted credit note "In Payment" with
#    the same amount.
# 6. Find exactly one open outbound PayPal refund payment
#    linked to that credit note.
# 7. Store the reference ID on the payment
#    (existing field x_studio_shopify_payment_id).
# 8. Validate accounting lines and reconcile the bank
#    suspense line with the payment clearing line.
# 9. Confirm: credit note Paid, payment matched, bank line
#    reconciled. Write a log entry.
#
# Anything unclear -> UserError, nothing is changed.
#
# Not processed: chargebacks, disputes, reversals, fees,
# withdrawals, partial refunds, multi-credit-note refunds,
# foreign-currency differences, ambiguous matches.
# =========================================================


# ---------------------------------------------------------
# 0. Configuration
# ---------------------------------------------------------

CUSTOM_FIELD_NAME = "x_studio_shopify_payment_id"

DATE_TOLERANCE_DAYS = 7


# ---------------------------------------------------------
# 1. Validate selected record
# ---------------------------------------------------------

if not records or len(records) != 1:
    raise UserError(
        "Please select exactly one PayPal refund bank transaction."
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

if bank_line.amount >= 0:
    raise UserError(
        "This worker only supports negative PayPal refund "
        "transactions.\n\nBank: %s\nAmount: %s"
        % (bank_line.display_name, bank_line.amount)
    )

if bank_line.is_reconciled:
    raise UserError(
        "This bank transaction is already reconciled.\n\nBank: %s"
        % bank_line.display_name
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

if "refund" not in lower_label:
    raise UserError(
        "The bank label does not contain 'Refund'.\n\nLabel: %s"
        % original_label
    )

excluded_terms = [
    "chargeback",
    "dispute",
    "withdrawal",
    "money transfer",
    "currency conversion",
    "reversal",
    "fee",
    "gebühr",
]

for excluded_term in excluded_terms:
    if excluded_term in lower_label:
        raise UserError(
            "This transaction is excluded from refund "
            "reconciliation.\n\nDetected term: %s\nBank label: %s"
            % (excluded_term, original_label)
        )

bank_currency = (
    bank_line.currency_id
    or bank_line.company_id.currency_id
)

refund_amount = abs(bank_line.amount)


# ---------------------------------------------------------
# 4. Extract reference ID from bank label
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

reference_id = ""

for part in parts:
    token = part.strip()

    if (
        token.isalnum()
        and len(token) >= 20
        and len(token) <= 40
    ):
        reference_id = token
        break

if not reference_id:
    raise UserError(
        "No Shopify/PayPal reference ID was found in the bank "
        "label.\n\nBank label:\n%s"
        % original_label
    )


# ---------------------------------------------------------
# 5. Check duplicate bank imports
# ---------------------------------------------------------

duplicate_bank_lines = BankLine.search([
    ("company_id", "=", bank_line.company_id.id),
    ("journal_id", "=", bank_line.journal_id.id),
    ("id", "!=", bank_line.id),
    ("amount", "=", bank_line.amount),
    ("is_reconciled", "=", True),
    ("payment_ref", "ilike", reference_id),
], limit=3)

if duplicate_bank_lines:
    raise UserError(
        "Possible duplicate PayPal refund transaction found.\n\n"
        "Current bank transaction: %s\nReference ID: %s\n"
        "Already reconciled: %s\n\nNothing has been changed."
        % (
            bank_line.display_name,
            reference_id,
            ", ".join(duplicate_bank_lines.mapped("display_name")),
        )
    )


# ---------------------------------------------------------
# 6. Find Emipro queue records -> exactly one Shopify order
# ---------------------------------------------------------

queue_lines = QueueLine.search([
    ("order_data", "ilike", reference_id),
], order="write_date desc, id desc", limit=50)

if not queue_lines:
    raise UserError(
        "No Emipro queue record contains this reference ID.\n\n"
        "Reference ID: %s" % reference_id
    )

queue_order_names = []
queue_ids_for_log = []

for queue_line in queue_lines:
    raw_data = queue_line.order_data or ""

    if reference_id not in raw_data:
        continue

    queue_ids_for_log.append(str(queue_line.id))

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

if len(queue_order_names) != 1:
    raise UserError(
        "Unsafe result: expected exactly one Shopify order, but "
        "found %s.\n\nOrders:\n%s\n\nNothing has been changed."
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
        "Expected exactly one Odoo sale order for %s, but found "
        "%s.\n\nNothing has been changed."
        % (shopify_order_name, len(sale_orders))
    )

sale_order = sale_orders[0]


# ---------------------------------------------------------
# 7. Find exactly one matching credit note "In Payment"
# ---------------------------------------------------------

credit_note_ids = []

for document in sale_order.invoice_ids:
    if (
        document.move_type == "out_refund"
        and document.state == "posted"
        and document.payment_state == "in_payment"
        and document.company_id == bank_line.company_id
        and document.currency_id == bank_currency
        and bank_currency.is_zero(
            abs(document.amount_total) - refund_amount
        )
    ):
        credit_note_ids.append(document.id)

credit_notes = Move.browse(credit_note_ids)

if len(credit_notes) != 1:
    raise UserError(
        "Expected exactly one posted credit note 'In Payment' "
        "with amount %s %s for order %s, but found %s.\n\n"
        "Nothing has been changed."
        % (
            refund_amount,
            bank_currency.name,
            sale_order.display_name,
            len(credit_notes),
        )
    )

credit_note = credit_notes[0]


# ---------------------------------------------------------
# 8. Find exactly one open outbound PayPal refund payment
# ---------------------------------------------------------

payment_candidates = Payment.search([
    ("company_id", "=", bank_line.company_id.id),
    ("journal_id", "=", bank_line.journal_id.id),
    ("payment_type", "=", "outbound"),
    ("partner_type", "=", "customer"),
    ("state", "in", ["in_process", "paid"]),
    ("invoice_ids", "in", [credit_note.id]),
], limit=20)

safe_payment_ids = []

for candidate in payment_candidates:
    current_reference = (candidate[CUSTOM_FIELD_NAME] or "").strip()

    date_ok = False

    if bank_line.date and candidate.date:
        date_ok = (
            abs((bank_line.date - candidate.date).days)
            <= DATE_TOLERANCE_DAYS
        )

    if (
        candidate.currency_id == bank_currency
        and bank_currency.is_zero(candidate.amount - refund_amount)
        and candidate.partner_id.commercial_partner_id
        == credit_note.partner_id.commercial_partner_id
        and credit_note in candidate.invoice_ids
        and not candidate.is_matched
        and (
            not current_reference
            or current_reference == reference_id
        )
        and date_ok
    ):
        safe_payment_ids.append(candidate.id)

safe_payments = Payment.browse(safe_payment_ids)

if len(safe_payments) != 1:
    raise UserError(
        "Expected exactly one open outbound PayPal refund "
        "payment, but found %s.\n\n"
        "Order: %s\nCredit note: %s\nAmount: %s %s\n"
        "Reference ID: %s\n\nNothing has been changed."
        % (
            len(safe_payments),
            sale_order.display_name,
            credit_note.display_name,
            refund_amount,
            bank_currency.name,
            reference_id,
        )
    )

payment = safe_payments[0]


# ---------------------------------------------------------
# 9. Reference ID must not be used on another payment
# ---------------------------------------------------------

existing_reference = (payment[CUSTOM_FIELD_NAME] or "").strip()

# PayPal uses the ORIGINAL payment's transaction ID in the
# refund label. The incoming worker already stored that ID on
# the original inbound payment of the same order. That is
# expected and allowed - but only if that inbound payment
# belongs to an invoice of THIS sale order.

other_payments = Payment.search([
    (CUSTOM_FIELD_NAME, "=", reference_id),
    ("id", "!=", payment.id),
], limit=10)

order_invoices = sale_order.invoice_ids.filtered(
    lambda move: move.move_type == "out_invoice"
)

blocking_payments = Payment.browse([])

for other_payment in other_payments:

    is_original_order_payment = (
        other_payment.payment_type == "inbound"
        and bool(other_payment.invoice_ids & order_invoices)
    )

    if not is_original_order_payment:
        blocking_payments = blocking_payments | other_payment

if blocking_payments:
    raise UserError(
        "This reference ID is already stored on another Odoo "
        "payment that is not the original payment of order %s."
        "\n\nReference ID: %s\nOther payment(s): %s\n\n"
        "Nothing has been changed."
        % (
            sale_order.display_name,
            reference_id,
            ", ".join(blocking_payments.mapped("display_name")),
        )
    )


# ---------------------------------------------------------
# 10. Find the open payment clearing line
# ---------------------------------------------------------

outstanding_account = payment.outstanding_account_id

if not outstanding_account:
    raise UserError(
        "Payment %s has no outstanding account."
        % payment.display_name
    )

if not outstanding_account.reconcile:
    raise UserError(
        "The outstanding account does not allow reconciliation."
        "\n\nAccount: %s" % outstanding_account.display_name
    )

if not payment.move_id:
    raise UserError(
        "Payment %s has no journal entry." % payment.display_name
    )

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


# ---------------------------------------------------------
# 11. Find the bank suspense line
# ---------------------------------------------------------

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


# ---------------------------------------------------------
# 12. Balances must cancel each other out
#     (bank suspense +54 / payment clearing -54)
# ---------------------------------------------------------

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

# ---------------------------------------------------------
# 13. Store reference ID on the payment
# ---------------------------------------------------------

id_was_stored = False

if not existing_reference:
    payment.write({CUSTOM_FIELD_NAME: reference_id})
    id_was_stored = True


# ---------------------------------------------------------
# 14. Format bank transaction label
# ---------------------------------------------------------

customer_name = (
    payment.partner_id.name
    or bank_line.partner_name
    or ""
).strip()

new_payment_ref = "%s | %s | Refund" % (
    sale_order.name,
    reference_id,
)

if customer_name:
    new_payment_ref = "%s | %s" % (new_payment_ref, customer_name)

label_was_updated = False

if original_label != new_payment_ref:
    bank_line.write({"payment_ref": new_payment_ref})
    label_was_updated = True


# ---------------------------------------------------------
# 15. Move bank suspense line and reconcile
# ---------------------------------------------------------

suspense_line.with_context(
    skip_account_move_synchronization=True
).write({
    "account_id": outstanding_account.id,
    "partner_id": payment.partner_id.id,
    "name": reference_id,
})

(suspense_line + payment_line).reconcile()


# ---------------------------------------------------------
# 16. Confirm final accounting state
#     (any failure here rolls everything back)
# ---------------------------------------------------------

if not payment.is_matched:
    raise UserError(
        "Reconciled, but payment %s is not marked as matched."
        % payment.display_name
    )

if credit_note.payment_state != "paid":
    raise UserError(
        "Reconciled, but credit note %s is not Paid.\n\n"
        "Current payment state: %s"
        % (credit_note.display_name, credit_note.payment_state)
    )

if not bank_line.is_reconciled:
    raise UserError(
        "Reconciled, but bank transaction %s is not marked as "
        "reconciled." % bank_line.display_name
    )


# ---------------------------------------------------------
# 17. Audit log
# ---------------------------------------------------------

log(
    (
        "PAYPAL AUTO SUCCESS | "
        "Type=Refund | "
        "Order=%s | "
        "Credit note=%s | "
        "Payment=%s | "
        "Bank=%s | "
        "Customer=%s | "
        "Amount=-%s %s | "
        "Reference ID=%s | "
        "Queue IDs=%s | "
        "ID stored=%s | "
        "Label updated=%s"
    )
    % (
        sale_order.display_name,
        credit_note.display_name,
        payment.display_name,
        bank_line.display_name,
        payment.partner_id.display_name or "-",
        refund_amount,
        bank_currency.name,
        reference_id,
        ", ".join(queue_ids_for_log),
        id_was_stored,
        label_was_updated,
    ),
    level="info",
)


# ---------------------------------------------------------
# 18. Success notification (only visible on manual run)
# ---------------------------------------------------------

action = {
    "type": "ir.actions.client",
    "tag": "display_notification",
    "params": {
        "title": "PayPal refund reconciliation completed",
        "message": (
            "Bank transaction %s was matched with refund payment %s "
            "and credit note %s."
            % (
                bank_line.display_name,
                payment.display_name,
                credit_note.display_name,
            )
        ),
        "type": "success",
        "sticky": True,
    },
}
