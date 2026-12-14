# =========================================================
# PRODUCTION PAYPAL AUTOMATION ROUTER  (multi-line version)
#
# Scheduled action: AUTO - PayPal Incoming Reconciliation
# Model: account.bank.statement.line
#
# Required Server Actions:
#
# 1. WORKER - PayPal Incoming Reconciliation
# 2. WORKER - PayPal Refund Reconciliation
#
# Supported:
#
# Positive PayPal customer receipt:
#     -> Incoming worker
#
# Negative PayPal line containing "Refund":
#     -> Refund worker
#
# Automatically skipped for manual handling:
#
# - duplicate bank transactions
# - refund without a matching credit note
# - refund with multiple matching credit notes
# - missing Shopify queue data
# - ambiguous Shopify orders
# - unsupported transactions
#
# CHANGES compared to the previous version:
#
# A. Loop guard: the router stops if it is started from
#    inside a worker (this is what caused the endless loop
#    when action 1697 contained router code).
#
# B. Up to MAX_PROCESS_PER_RUN safe lines are processed per
#    run (before: only one).
#
# C. Each worker runs inside its own savepoint. If a worker
#    fails on one line, ONLY that line is rolled back, the
#    error is logged, and the router continues with the next
#    line. One bad line no longer blocks the whole cron.
#
# D. One summary log line at the end of every run.
#
# E. Incoming lines without Emipro queue data are passed to
#    the incoming worker for a strict backup match instead of
#    being skipped (refunds still require queue data).
# =========================================================


# =========================================================
# 0. CONFIGURATION
# =========================================================

INCOMING_WORKER_NAME = (
    "WORKER - PayPal Incoming Reconciliation"
)

REFUND_WORKER_NAME = (
    "WORKER - PayPal Refund Reconciliation"
)

# Production activation date.
#
# Do not set this to 2026-01-01 until the recent production
# transactions have been tested successfully.

START_DATE = "2026-08-05"

# Controlled test:
#
# TEST_REFERENCE_ID = "exact_reference_id"
#
# Automatic mode:
#
# TEST_REFERENCE_ID = ""

TEST_REFERENCE_ID = ""

# Number of unreconciled PayPal lines inspected per run.

SCAN_LIMIT = 500

# Maximum number of safe lines handed to a worker per run.
# Start low on production (e.g. 5), raise to 20 when stable.

MAX_PROCESS_PER_RUN = 20

# Log one warning line for every skipped bank line.
# True  = detailed (needed for investigations, many log rows)
# False = only the summary line per run (much less logging)

LOG_SKIP_DETAILS = False

# Backup match for incoming lines without Emipro queue data
# (approved by Patricia 13 Dec 2026). The rule itself lives in
# "WORKER - PayPal Incoming Reconciliation".
BACKUP_MATCH_ENABLED = True

# STAGING TEST ONLY: with a TEST_REFERENCE_ID set, treat that
# incoming line as if it had no queue data, to test the
# backup match. Must be False in production.
FORCE_BACKUP_TEST = False


# =========================================================
# 0b. LOOP GUARD
# =========================================================

if env.context.get("paypal_automatic_run"):
    raise UserError(
        "PayPal router was called from inside a worker.\n\n"
        "Check that the worker server actions contain worker "
        "code and not router code."
    )


# =========================================================
# 1. MODELS
# =========================================================

BankLine = env["account.bank.statement.line"]
ServerAction = env["ir.actions.server"]
Journal = env["account.journal"]
QueueLine = env["shopify.order.data.queue.line.ept"]
SaleOrder = env["sale.order"]
Move = env["account.move"]


# =========================================================
# 2. FIND WORKERS
# =========================================================

incoming_workers = ServerAction.search([
    ("name", "=", INCOMING_WORKER_NAME),
    ("model_id.model", "=", "account.bank.statement.line"),
], limit=3)

if len(incoming_workers) != 1:
    raise UserError(
        "Expected exactly one incoming worker.\n\n"
        "Worker name:\n%s\n\nFound: %s"
        % (INCOMING_WORKER_NAME, len(incoming_workers))
    )

incoming_worker = incoming_workers[0]

refund_workers = ServerAction.search([
    ("name", "=", REFUND_WORKER_NAME),
    ("model_id.model", "=", "account.bank.statement.line"),
], limit=3)

if len(refund_workers) != 1:
    raise UserError(
        "Expected exactly one refund worker.\n\n"
        "Worker name:\n%s\n\nFound: %s"
        % (REFUND_WORKER_NAME, len(refund_workers))
    )

refund_worker = refund_workers[0]


# =========================================================
# 3. FIND PAYPAL JOURNAL
# =========================================================

paypal_journals = Journal.search([
    ("company_id", "=", env.company.id),
    ("type", "=", "bank"),
    ("active", "=", True),
    ("name", "ilike", "paypal"),
], limit=3)

if len(paypal_journals) != 1:
    raise UserError(
        "Expected exactly one active PayPal bank journal, "
        "but found %s.\n\nCompany:\n%s\n\nJournals:\n%s"
        % (
            len(paypal_journals),
            env.company.display_name,
            "\n".join(paypal_journals.mapped("display_name"))
            or "None",
        )
    )

paypal_journal = paypal_journals[0]


# =========================================================
# 4. START LOG
# =========================================================

log(
    (
        "PAYPAL AUTO ROUTER START | "
        "Company=%s | "
        "Journal=%s | "
        "Start date=%s | "
        "Test reference=%s | "
        "Scan limit=%s | "
        "Max per run=%s"
    )
    % (
        env.company.display_name,
        paypal_journal.display_name,
        START_DATE,
        TEST_REFERENCE_ID or "Automatic mode",
        SCAN_LIMIT,
        MAX_PROCESS_PER_RUN,
    ),
    level="info",
)


# =========================================================
# 5. SEARCH UNRECONCILED PAYPAL TRANSACTIONS
# =========================================================

candidate_domain = [
    ("company_id", "=", env.company.id),
    ("journal_id", "=", paypal_journal.id),
    ("is_reconciled", "=", False),
    ("payment_ref", "!=", False),
    ("date", ">=", START_DATE),
]

if TEST_REFERENCE_ID:
    candidate_domain.append(
        ("payment_ref", "ilike", TEST_REFERENCE_ID)
    )

candidate_lines = BankLine.search(
    candidate_domain,
    order="date desc, id desc",
    limit=SCAN_LIMIT,
)


# =========================================================
# 6. COUNTERS
# =========================================================

positive_seen_count = 0
refund_seen_count = 0

invalid_count = 0
unsupported_count = 0
no_queue_count = 0
ambiguous_order_count = 0
missing_sale_order_count = 0
duplicate_count = 0

refund_no_credit_note_count = 0
refund_multiple_credit_notes_count = 0

processed_count = 0
failed_count = 0
not_reached_count = 0

backup_processed_count = 0

processed_names = []
failed_names = []


# =========================================================
# 7. EXCLUDED POSITIVE TRANSACTION TERMS
# =========================================================

excluded_incoming_terms = [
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
    "gebühr",
    "rückerstattung",
    "erstattung",
]


# =========================================================
# 8. SCAN AND PROCESS SAFE CANDIDATES
# =========================================================

for candidate in candidate_lines:

    # -----------------------------------------------------
    # Stop processing when the per-run limit is reached.
    # Remaining lines are handled in the next run.
    # -----------------------------------------------------

    if processed_count + failed_count >= MAX_PROCESS_PER_RUN:
        not_reached_count = not_reached_count + 1
        continue

    label = (candidate.payment_ref or "").strip()

    if not label:
        invalid_count = invalid_count + 1
        continue

    lower_label = label.lower()

    candidate_type = ""
    candidate_currency = (
        candidate.currency_id
        or candidate.company_id.currency_id
    )


    # -----------------------------------------------------
    # A. Classify transaction
    # -----------------------------------------------------

    if candidate.amount > 0:

        positive_seen_count = positive_seen_count + 1

        excluded = False

        for excluded_term in excluded_incoming_terms:
            if excluded_term in lower_label:
                excluded = True
                break

        if excluded:
            unsupported_count = unsupported_count + 1
            continue

        candidate_type = "Incoming"

    elif candidate.amount < 0 and "refund" in lower_label:

        refund_seen_count = refund_seen_count + 1
        candidate_type = "Refund"

    else:

        unsupported_count = unsupported_count + 1
        continue


    # -----------------------------------------------------
    # B. Extract Shopify/PayPal reference ID
    # -----------------------------------------------------

    parts = (
        label.replace("|", " ")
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

        invalid_count = invalid_count + 1

        if LOG_SKIP_DETAILS:
            log(
                (
                    "PAYPAL AUTO SKIPPED | "
                    "Reason=Invalid reference | "
                    "Type=%s | Bank=%s | Bank ID=%s | Date=%s | "
                    "Amount=%s | Label=%s | "
                    "Manual handling required=True"
                )
                % (
                    candidate_type,
                    candidate.display_name,
                    candidate.id,
                    candidate.date,
                    candidate.amount,
                    label,
                ),
                level="warning",
            )

        continue


    # -----------------------------------------------------
    # C. Controlled exact-reference test
    # -----------------------------------------------------

    if TEST_REFERENCE_ID and reference_id != TEST_REFERENCE_ID:
        continue


    # -----------------------------------------------------
    # D. Find matching Emipro queue records
    # -----------------------------------------------------

    queue_lines = QueueLine.search([
        ("order_data", "ilike", reference_id),
    ], order="write_date desc, id desc", limit=50)

    # Staging test switch: pretend there is no queue data
    if (
        FORCE_BACKUP_TEST
        and TEST_REFERENCE_ID
        and candidate_type == "Incoming"
    ):
        queue_lines = QueueLine.browse([])

    use_backup = False
    order_label = "-"

    if not queue_lines:

        no_queue_count = no_queue_count + 1

        # Incoming payments without queue data go to the
        # incoming worker, which tries the strict backup match.
        if candidate_type == "Incoming" and BACKUP_MATCH_ENABLED:
            use_backup = True
            order_label = "- (backup match)"

    if not queue_lines and not use_backup:

        if LOG_SKIP_DETAILS:
            log(
                (
                    "PAYPAL AUTO SKIPPED | "
                    "Reason=No Emipro queue | "
                    "Type=%s | Bank=%s | Bank ID=%s | "
                    "Reference ID=%s | Amount=%s %s | "
                    "Manual handling required=True"
                )
                % (
                    candidate_type,
                    candidate.display_name,
                    candidate.id,
                    reference_id,
                    candidate.amount,
                    candidate_currency.name,
                ),
                level="warning",
            )

        continue


    if not use_backup:

        # -----------------------------------------------------
        # E. Extract Shopify order names
        # -----------------------------------------------------

        queue_order_names = []
        matching_queue_ids = []

        for queue_line in queue_lines:

            raw_data = queue_line.order_data or ""

            if reference_id not in raw_data:
                continue

            matching_queue_ids.append(str(queue_line.id))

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


        # -----------------------------------------------------
        # F. Require exactly one Shopify order
        # -----------------------------------------------------

        if len(queue_order_names) != 1:

            ambiguous_order_count = ambiguous_order_count + 1

            if LOG_SKIP_DETAILS:
                log(
                    (
                        "PAYPAL AUTO SKIPPED | "
                        "Reason=Ambiguous Shopify order | "
                        "Type=%s | Bank=%s | Reference ID=%s | "
                        "Orders=%s | Queue IDs=%s | "
                        "Manual handling required=True"
                    )
                    % (
                        candidate_type,
                        candidate.display_name,
                        reference_id,
                        ", ".join(queue_order_names) or "None",
                        ", ".join(matching_queue_ids) or "None",
                    ),
                    level="warning",
                )

            continue

        candidate_order_name = queue_order_names[0]


        # -----------------------------------------------------
        # G. Find Odoo sale order
        # -----------------------------------------------------

        sale_orders = SaleOrder.search([
            ("company_id", "=", candidate.company_id.id),
            ("name", "=", candidate_order_name),
        ], limit=3)

        if len(sale_orders) != 1:

            missing_sale_order_count = missing_sale_order_count + 1

            if LOG_SKIP_DETAILS:
                log(
                    (
                        "PAYPAL AUTO SKIPPED | "
                        "Reason=Odoo sale order not unique | "
                        "Type=%s | Shopify order=%s | Bank=%s | "
                        "Reference ID=%s | Orders found=%s | "
                        "Manual handling required=True"
                    )
                    % (
                        candidate_type,
                        candidate_order_name,
                        candidate.display_name,
                        reference_id,
                        len(sale_orders),
                    ),
                    level="warning",
                )

            continue

        sale_order = sale_orders[0]


        # -----------------------------------------------------
        # H. Skip duplicate bank imports
        # -----------------------------------------------------

        duplicate_lines = BankLine.search([
            ("company_id", "=", candidate.company_id.id),
            ("journal_id", "=", candidate.journal_id.id),
            ("id", "!=", candidate.id),
            ("amount", "=", candidate.amount),
            ("is_reconciled", "=", True),
            ("payment_ref", "ilike", reference_id),
        ], limit=3)

        if duplicate_lines:

            duplicate_count = duplicate_count + 1

            if LOG_SKIP_DETAILS:
                log(
                    (
                        "PAYPAL AUTO SKIPPED DUPLICATE | "
                        "Type=%s | Order=%s | Current Bank=%s | "
                        "Current Bank ID=%s | "
                        "Already reconciled bank=%s | "
                        "Reference ID=%s | Amount=%s %s | "
                        "Manual handling required=True"
                    )
                    % (
                        candidate_type,
                        sale_order.display_name,
                        candidate.display_name,
                        candidate.id,
                        ", ".join(duplicate_lines.mapped("display_name")),
                        reference_id,
                        candidate.amount,
                        candidate_currency.name,
                    ),
                    level="warning",
                )

            continue


        # -----------------------------------------------------
        # I. Refund-specific credit-note readiness check
        # -----------------------------------------------------

        if candidate_type == "Refund":

            refund_amount = abs(candidate.amount)

            matching_credit_note_ids = []

            for document in sale_order.invoice_ids:

                if (
                    document.move_type == "out_refund"
                    and document.state == "posted"
                    and document.payment_state == "in_payment"
                    and document.currency_id == candidate_currency
                    and candidate_currency.is_zero(
                        abs(document.amount_total) - refund_amount
                    )
                    and document.partner_id.commercial_partner_id
                    == sale_order.partner_id.commercial_partner_id
                    and document.company_id == candidate.company_id
                ):
                    matching_credit_note_ids.append(document.id)

            matching_credit_notes = Move.browse(matching_credit_note_ids)

            if not matching_credit_notes:

                refund_no_credit_note_count = (
                    refund_no_credit_note_count + 1
                )

                if LOG_SKIP_DETAILS:

                    all_credit_note_names = []

                    for document in sale_order.invoice_ids:
                        if document.move_type == "out_refund":
                            all_credit_note_names.append(
                                "%s[%s/%s/%s]"
                                % (
                                    document.display_name,
                                    document.state,
                                    document.payment_state,
                                    document.amount_total,
                                )
                            )

                    log(
                        (
                            "PAYPAL REFUND SKIPPED | "
                            "Reason=No unique posted credit note in payment | "
                            "Order=%s | Order status=%s | Bank=%s | "
                            "Bank ID=%s | Reference ID=%s | "
                            "Refund amount=%s %s | "
                            "Existing credit notes=%s | Queue IDs=%s | "
                            "Manual handling required=True"
                        )
                        % (
                            sale_order.display_name,
                            sale_order.state,
                            candidate.display_name,
                            candidate.id,
                            reference_id,
                            refund_amount,
                            candidate_currency.name,
                            ", ".join(all_credit_note_names) or "None",
                            ", ".join(matching_queue_ids) or "None",
                        ),
                        level="warning",
                    )

                continue

            if len(matching_credit_notes) > 1:

                refund_multiple_credit_notes_count = (
                    refund_multiple_credit_notes_count + 1
                )

                if LOG_SKIP_DETAILS:
                    log(
                        (
                            "PAYPAL REFUND SKIPPED | "
                            "Reason=Multiple matching credit notes | "
                            "Order=%s | Bank=%s | Bank ID=%s | "
                            "Reference ID=%s | Refund amount=%s %s | "
                            "Credit notes=%s | "
                            "Manual handling required=True"
                        )
                        % (
                            sale_order.display_name,
                            candidate.display_name,
                            candidate.id,
                            reference_id,
                            refund_amount,
                            candidate_currency.name,
                            ", ".join(
                                matching_credit_notes.mapped("display_name")
                            ),
                        ),
                        level="warning",
                    )

                continue


        order_label = sale_order.display_name

    # -----------------------------------------------------
    # J. Run the worker for this line inside a savepoint
    # -----------------------------------------------------

    if candidate_type == "Incoming":
        worker = incoming_worker
    else:
        worker = refund_worker

    log(
        (
            "PAYPAL AUTO WORKER START | "
            "Type=%s | Order=%s | Bank=%s | Bank ID=%s | "
            "Date=%s | Amount=%s %s | Reference ID=%s"
        )
        % (
            candidate_type + (" (backup)" if use_backup else ""),
            order_label,
            candidate.display_name,
            candidate.id,
            candidate.date,
            candidate.amount,
            candidate_currency.name,
            reference_id,
        ),
        level="info",
    )

    # Write all pending changes before the savepoint, so a
    # rollback only removes what this worker did.
    env.flush_all()
    env.cr.execute("SAVEPOINT paypal_router_line")

    try:

        worker.with_context(
            active_model="account.bank.statement.line",
            active_id=candidate.id,
            active_ids=[candidate.id],
            paypal_automatic_run=True,
            paypal_force_backup_match=(
                use_backup and FORCE_BACKUP_TEST
            ),
        ).run()

        env.flush_all()
        env.cr.execute("RELEASE SAVEPOINT paypal_router_line")

        processed_count = processed_count + 1

        if use_backup:
            backup_processed_count = backup_processed_count + 1

        processed_names.append(
            "%s (%s%s)"
            % (
                candidate.display_name,
                candidate_type,
                " backup" if use_backup else "",
            )
        )

    except UserError as worker_error:

        # Undo only this worker's changes and continue.
        env.cr.execute("ROLLBACK TO SAVEPOINT paypal_router_line")
        env.cr.execute("RELEASE SAVEPOINT paypal_router_line")
        env.invalidate_all()

        failed_count = failed_count + 1
        failed_names.append(
            "%s (%s)" % (candidate.display_name, candidate_type)
        )

        log(
            (
                "PAYPAL AUTO WORKER FAILED | "
                "Type=%s | Order=%s | Bank=%s | Bank ID=%s | "
                "Reference ID=%s | Error=%s | "
                "Manual handling required=True"
            )
            % (
                candidate_type + (" (backup)" if use_backup else ""),
                order_label,
                candidate.display_name,
                candidate.id,
                reference_id,
                str(worker_error).replace("\n", " "),
            ),
            level="warning",
        )


# =========================================================
# 9. SUMMARY LOG (one line per run)
# =========================================================

log(
    (
        "PAYPAL AUTO ROUTER SUMMARY | "
        "Journal=%s | "
        "Start date=%s | "
        "Scanned=%s | "
        "Processed=%s | "
        "Backup matched=%s | "
        "Failed=%s | "
        "Not checked (limit reached)=%s | "
        "Positive seen=%s | "
        "Refunds seen=%s | "
        "Invalid=%s | "
        "Unsupported=%s | "
        "No queue=%s | "
        "Ambiguous order=%s | "
        "Missing sale order=%s | "
        "Duplicates skipped=%s | "
        "Refund no credit note=%s | "
        "Refund multiple credit notes=%s | "
        "Processed lines=%s | "
        "Failed lines=%s | "
        "Test reference=%s"
    )
    % (
        paypal_journal.display_name,
        START_DATE,
        len(candidate_lines),
        processed_count,
        backup_processed_count,
        failed_count,
        not_reached_count,
        positive_seen_count,
        refund_seen_count,
        invalid_count,
        unsupported_count,
        no_queue_count,
        ambiguous_order_count,
        missing_sale_order_count,
        duplicate_count,
        refund_no_credit_note_count,
        refund_multiple_credit_notes_count,
        ", ".join(processed_names) or "-",
        ", ".join(failed_names) or "-",
        TEST_REFERENCE_ID or "Automatic mode",
    ),
    level="info",
)
