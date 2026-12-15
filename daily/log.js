// Daily work log – one entry per task, newest at the bottom.
// To add a day: copy one entry, change the fields, commit + push.
// date: YYYY-MM-DD · area: Shopify | Odoo | Odoo · DHL | Odoo · Shipping | Other
// status: Live | Done | In progress | Staging | Reference
// link: path from the site root (optional)
window.IQ_LOG = [
  {
    date: "2026-10-13",
    area: "Odoo · DHL",
    title: "DHL Receiver ID – knowledge page",
    summary: "How DHL return Receiver IDs work in Odoo.",
    status: "Reference",
    link: "DHL_Receiver_ID_Odoo_Knowledge.html"
  },
  {
    date: "2026-10-14",
    area: "Odoo · DHL",
    title: "DHL automations – updated configuration (PDF)",
    summary: "DHL configuration changes documented as a printable PDF.",
    status: "Staging",
    link: "IQ_Dogsport_DHL_Automations_Updated_2026-10-14.pdf"
  },
  {
    date: "2026-10-19",
    area: "Shopify",
    title: "Product merge MFJ 3.0 Unisex / Damen",
    summary: "Colour products merged into one product with variants: Odoo SKU check, import, connector, Judge.me groups, go-live.",
    status: "Done",
    link: "shopify/product-merge/"
  },
  {
    date: "2026-10-19",
    area: "Shopify",
    title: "Winter Insider Campaign 2026",
    summary: "Free MagDock voucher for winter-model buyers: Flow, segment, discount code, order email, newsletter.",
    status: "Live",
    link: "shopify/winter-insider-campaign-2026/"
  },
  {
    date: "2026-10-19",
    area: "Shopify",
    title: "Theme fixes",
    summary: "Judge.me button, unit price on product page and collection cards, Fit & Sizing tab only with size chart, English option names.",
    status: "Live",
    link: "shopify/theme-fixes-2026-10-19/"
  },
  {
    date: "2026-10-19",
    area: "Odoo · DHL",
    title: "DHL shipping & return automations page",
    summary: "Carrier selection, carrier sync to deliveries, return Receiver IDs (Odoo 19).",
    status: "Staging",
    link: "dhl-automations.html"
  },
  {
    date: "2026-10-20",
    area: "Odoo",
    title: "Scrap Orders integration",
    summary: "Scrap into Defektlager creates a claim case automatically, same logic as Returns/Repairs.",
    status: "Live",
    link: "odoo/scrap-integration/"
  },
  {
    date: "2026-10-20",
    area: "Odoo · DHL",
    title: "DHL production rollout – status",
    summary: "Carriers live in Production, receiver automation, findings on Shopify/GLS carrier flow, switch-day checklist.",
    status: "In progress",
    link: "odoo/dhl-production-rollout/"
  },
  {
    date: "2026-10-21",
    area: "Shopify",
    title: "Welcome-IQ discount – IQ products only",
    summary: "10 % newsletter code limited to IQ products via hidden collection Welcome-Rabatt; no-discount tag on winter coats; texts in newsletter box and Flow email. Tested in checkout.",
    status: "Live",
    link: "shopify/welcome-iq-discount/"
  },
  {
    date: "2026-10-21",
    area: "Odoo · Shipping",
    title: "GLS: 3 labels instead of 4 (S00461)",
    summary: "Missing box on a finished delivery: repacking a Done delivery doesn't work in Odoo 19; fix with an extra GLS label.",
    status: "Done",
    link: "odoo/gls-extra-package-s00461/"
    },
  {
    date: "2026-10-21",
    area: "Odoo · Shipping",
    title: "Deliveries: release only by authorised users",
    summary: "Group Check Availability erlaubt (5 users); Check Availability and Waiting-Validate hidden for others in Studio; automation blocks Waiting → Done outside the group, also in the Barcode app.",
    status: "Live",
    link: "odoo/delivery-validation-restrictions/"
  },
  {
  date: "2026-10-22",
  area: "Odoo",
  status: "In progress",
  title: "Overtime threshold notification: weekly check + month-end summary",
  summary: "Rewrote the overtime alert cron from a lifetime-balance check (never reset) to a rolling 7-day check scaled to each employee's own contracted hours, added a month-end total-hours summary for managers, and cleaned up 15 stale alerts the old logic had created.",
  link: "odoo/overtime-threshold-notification/index.html"
},
  {
    date: "2026-10-23",
    area: "Odoo",
    title: "Shopify instance archived by mistake – webhooks & schedulers restored",
    summary: "Production Shopify instance archived and reactivated by mistake: webhooks deleted, 2 schedulers off, orders stopped syncing. Diagnosed with read-only commands, schedulers 105/101 re-enabled, webhooks re-created one by one, missed orders imported, verified end to end.",
    status: "Done",
    link: "odoo/shopify-instance-archive-2026-10-23/"
  },
    {
    date: "2026-10-26",
    area: "Odoo · Attendances",
    title: "Overtime check: weekly on Mondays, always notify",
    summary: "Weekly overtime check now runs only on Mondays and looks at the previous week (Mon–Sun) instead of a rolling 7 days. A new to-do is created every week an employee is over the threshold, even if last week's to-do is still open. Week dates now shown in the to-do title. Month-end summary unchanged.",
    status: "Live",
    link: "odoo/overtime-threshold-notification/"
  },
  {
    date: "2026-10-26",
    area: "Odoo · Shipping",
    title: "Carrier assignment: Germany → DHL, international → GLS",
    summary: "Fixed Shipping add (condition never matched), new GLS rule, removed carrier actions from incoterm rules, archived Auto Set Carrier. Tested in staging with Odoo orders and Shopify test-store orders; production checklist ready.",
    status: "Staging",
    link: "odoo/dhl-gls-carrier-assignment/"
  },
  {
    date: "2026-10-26",
    area: "Odoo",
    title: "Shopify orders linked to archived products – duplicate mappings",
    summary: "Reactivating the instance on 23.10 re-activated old Shopify layer mappings: 27 wrong mappings, orders #IQD-99056/99075/99099 got archived or wrong products. Mappings 749 and 1169 archived and verified; 25 remaining, orders to correct.",
    status: "In progress",
    link: "odoo/shopify-duplicate-mappings/"
  },
  {
    date: "2026-10-26",
    area: "Shopify · Gift cards",
    title: "Gift cards – physical cards without code & custom amounts blocked",
    summary: "Customer complaint #IQD-95299: printed code never existed in Shopify; replacement 125 € card created with the same code. Root cause: Gift Card Hero physical-card auto assignment disabled; 9 more pre-21.09 orders without card. Custom amounts fail with 400 since ~20.10; support request sent to Syncube.",
    status: "Waiting for support",
    link: "odoo/gift-card-hero-2026-10-26/"
  },
  {
    date: "2026-10-27",
    area: "Odoo · Shipping",
    title: "DHL Parcel DE live in Production – Germany DHL, international GLS",
    summary: "DHL Parcel DE live: Germany → DHL Parcel DE, international → GLS Germany. Found on go-live: Shopify orders arrive with fixed price carriers (GLS Deutschland 15, auto-created DHL Paket 27, GLS EU 11, Standard 21…) set by a write after create; rules extended and Delivery Method added to When updating. Block Validate rule, packing card badge, DHL pickup booked for 28.10.",
    status: "Live",
    link: "odoo/dhl-go-live-2026-10-27/"
  },

  {
    date: "2026-10-27",
    area: "Odoo · Shopify",
    title: "Product data queues stuck – duplicate Shopify template links",
    summary: "Product data queues stuck since 23.10 (Expected singleton product.template(89, 178)). Duplicate template links re-activated by the instance reactivation. Archived 205, 199, 332, 333 with before/after checks; PDQ006762 completed. Open: 316 (PSD), 114, remaining queues.",
    status: "In progress",
    link: "odoo/shopify-template-duplicates-2026-10-27/"
  },

  {
    date: "2026-10-27",
    area: "Shopify · Tax",
    title: "EU business customers charged VAT – status",
    summary: "EU B2B customers with a valid VAT ID charged gross price. Investigation open: checklist of Shopify tax settings, Odoo query for affected orders since 01.04.2026, report to Patricia.",
    status: "Open",
    link: "shopify/eu-b2b-vat-reverse-charge/"
  },
  {
    date: "2026-10-28",
    area: "Shopify · Tax",
    title: "EU VAT ID – Odoo automations + Shopify Dynamic tax (live)",
    summary: "Root cause: Emipro does not import the checkout VAT ID (only in Shopify order events) and Shopify keeps the gross price with fixed tax display. Live: Odoo automations 'IQ – EU VAT from Shopify reverse charge' + '0% tax on reverse-charge lines', #IQD-99202 corrected, Shopify Dynamic tax-inclusive pricing on (decision Florian). Open: monitor first Dynamic orders, EU price adjustment, past refunds.",
    status: "Live",
    link: "shopify/eu-b2b-vat-reverse-charge/"
  },
  {
    date: "2026-10-29",
    area: "Odoo · Returns",
    title: "DHL return label + reclamation form by email – one button",
    summary: "Automation sets DHL Parcel DE + deu on German returns; server action 'Send return label' (prod id 1777) creates the DHL label via print_return_label and opens DE/EN email with label + Retourenschein, posted in the ticket when the return comes from one. Fixes: trigger on create+edit, receiver set in same write, template attachments copied, no unlink, prod id, .sudo() for ir.model.fields. Limit: only for deliveries shipped with DHL.",
    status: "Live",
    link: "odoo/dhl-return-label-email-2026-10-29/"
  },
  {
    date: "2026-11-02",
    area: "Shopify",
    title: "Product merge: Patches K9 black + blue → one product",
    summary: "Duplicate + option Farbe, 11 variants (SKUs PAS/PAB unchanged), Odoo import 11/11, stock 1,684, price 12,00, redirects, service-ID upload field (Mini: Image Upload) only for Polizei/Zoll/Justiz/Police, EN translations.",
    status: "Live",
    link: "shopify/product-merge/#merges-patches-k9-readme"
  },
  {
    date: "2026-11-02",
    area: "Odoo",
    title: "Invoice tax-free notes § 4 Nr. 1a / 1b – only where they apply",
    summary: "Emipro view commercial_invoice_ept.report_invoice_document printed 1b + 1a on every 0-VAT invoice. New extension view 'IQ – Steuerfrei-Hinweise korrigiert' (seq 20): 1b = EU company with VAT ID, 1a = non-EU, none for DE. Tested in staging, live.",
    status: "Live",
    link: "odoo/invoice-tax-free-notes-2026-11-02/"
  },
  {
    date: "2026-11-03",
    area: "Odoo",
    title: "Invoice re-sent on returns – send only on the first delivery",
    summary: "Cybrosys automatic_invoice_and_post (stock.picking.button_validate) emailed all invoices of the order on every validated transfer, incl. returns. 'Auto Send Invoice' unticked + automation rule 52 'IQ – Send invoice on first delivery' (Transfer, State → Done, delivery, not a return): sends unsent posted invoices once. POS cash job unchanged. Tested in staging, live.",
    status: "Live",
    link: "odoo/invoice-resend-on-return-fix-2026-11-03/"
  },
  {
    date: "2026-11-03",
    area: "Odoo",
    title: "P00053 – MFJ 4.0 Damen grau fully booked (WH1/IN/00080)",
    summary: "Grey QC done (56 checked, 8 defective). Booked 345 in WH1/IN/00080 (XS 17, S 67, M 103, L 86, XL 44, 2XL 21, 3XL 3, 4XL 4), demand reduced for the 8 defective (claim Holfelder). 146 + 345 + 8 = 499. Backorder WH1/IN/00081 = 861 open: black 353 (QC running) + unisex 500 + 8 defective grey (claim).",
    status: "Done",
    link: "odoo/p00053-holfelder-mfj4-receipt-2026-10-31/"
  },
  {
    date: "2026-11-03",
    area: "Odoo · Shipping",
    title: "Exchange deliveries from tickets without carrier – fallback rule",
    summary: "WH1/OUT/07574 (ticket #00889) had no carrier: ticket Replace creates the delivery directly, no Propagation of carrier, rules 8/45 only on quotations, Auto Set Carrier archived since 27.10. New staging rule 'IQ – Delivery: carrier when empty' (DE → DHL Parcel DE, else GLS Germany, never overwrites). Edit trigger only on Carrier/Contact/Operation Type/Status.",
    status: "Staging",
    link: "odoo/carrier-fallback-ticket-deliveries-2026-11-03/"
  },
  {
    date: "2026-11-12",
    area: "Odoo · Returns / DHL",
    title: "DHL return label for returns without outbound DHL shipment",
    summary: "WH1/RET/00701 (ticket #00996): no return_id -> button hidden, BrowseInfo check 'no validated outbound DHL shipment'. View: not is_return_picking -> not carrier_id. Server action 1777 v2: return = is_return_picking or Returns operation type; no outbound DHL -> env['dhl.request'].create_return_shipment directly. Tested: label 545935501591.",
    status: "Live",
    link: "odoo/dhl-return-label-without-outbound-2026-11-12/"
  },
];

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-04", area: "Odoo", status: "In progress",
    title: "Goods Receipts app – built in staging",
    summary: "One card per supplier delivery: numbers, receipts, quality checks and all files read live from the PO. Automations for PO confirmation and receipt booking, Excel delivery-overview import, Upcoming deliveries calendar, kit parts.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-04", area: "Microsoft 365", status: "Waiting on decision",
    title: "Vacation mail coverage – out-of-office and backup",
    summary: "Exchange Administrator role assigned. Team guide published in Odoo Knowledge (article 172). Florian: each employee sets their own auto-reply and forwarding; Patricia and Florian decide the backups; not to mail@." },
  { date: "2026-11-04", area: "Outlook / Asana", status: "Done",
    title: "CD Company delivery dates in Outlook and Asana",
    summary: "4 delivery dates as milestones in Asana project Produktion CD and in the shared Outlook calendar CD Lieferungen (shared with Patricia, Florian, Elena, Anastasiia)." },
  { date: "2026-11-05", area: "Odoo", status: "Done in staging",
    title: "Goods Receipts app – tests, rejected deliveries, public calendar",
    summary: "Status logic tested (receipt, QC fail, inventory adjustment). Added: last-changed sorting, cards for all old POs, No PO yet badge, Excel attached to cards, Report rejected delivery, public delivery calendar without login. All in one install script.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-06", area: "Odoo", status: "Live",
    title: "Goods Receipts app live in production",
    summary: "Install script reviewed for side effects, production backup taken, script run once. App live with cards for all POs, icon set in Studio. Docs page with code section published.",
    link: "odoo/wareneingaenge/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-06", area: "Shopify / Brevo", status: "Ready to send",
    title: "MagDock voucher – eligibility check and voucher email",
    summary: "72 offer buyers found in the order export (47 MFJ 4.0, 24 winter coat). Code MAGDOCK-INSIDER tested: only works for tagged customers. Brevo list MagDock Insider 2026 (50 recipients) plus personal Outlook email for 14 non-subscribers. Email in newsletter design ready, waiting for Patricia's OK.",
    link: "shopify/magdock-voucher-2026/" },
  { date: "2026-11-06", area: "Customer service", status: "Done",
    title: "Return note for an order shipped abroad (GLS)",
    summary: "Package insert on letterhead: the return service is not available for returns from abroad; customers write to mail@iq-dogsport.de and we arrange the return." }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-06", area: "Odoo", status: "Live",
    title: "Goods Receipts app installed in production",
    summary: "Install script run once in production after a backup. Cards for all purchase orders, status from receipts, files, rejection form, upcoming deliveries.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-06", area: "Odoo", status: "Live",
    title: "Warehouse & team calendar – password, absences, new layout",
    summary: "Calendar page for staff without Odoo login: one password for deliveries and absences, approved absences of the whole month (no leave type), IQ logo, summary tiles, phone list view. Menu renamed to Warehouse & team calendar; key and password changed.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-06", area: "Odoo", status: "Live",
    title: "PDF delivery notes in Import delivery overview",
    summary: "Supplier delivery note PDF is linked to the existing purchase order card (no new card or delivery) and added to the calendar per article. Tested with Holfelder 2026-344819 on P00053: 499 jackets + 704 zipper-puller sets.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-06", area: "Odoo / Shopify", status: "Done",
    title: "P00053 receipt booked and Shopify stock fixed",
    summary: "Damen black + grey booked without the defective pieces from the QC report; rest on backorder. Holfelder invoice checked against the receipt. Black jacket stock did not sync – fixed with a manual stock export (reported to Emipro)." }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-09", area: "Odoo", status: "Live",
    title: "Calendar: My hours & vacation (employee PIN)",
    summary: "Employees log in on the warehouse calendar with their attendance PIN and see their overtime balance, how it is made up, vacation left and all their requests with status. Open requests are shown in orange on the shared calendar.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-09", area: "Odoo", status: "Live",
    title: "Calendar: Team overview for managers",
    summary: "Shared manager PIN opens one page with open requests to approve, overtime and vacation per employee, sick days and absences for the next 30 days. Every number links to the Odoo record.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-09", area: "Odoo", status: "Done",
    title: "Maintenance guide for the Goods Receipts app",
    summary: "Guide with where each part lives in Odoo, the safe way to change it, troubleshooting and the full code. Master install script brought in line with live." }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-09", area: "Odoo", status: "Live",
    title: "Calendar: My hours & vacation (employee PIN)",
    summary: "Employees log in on the warehouse calendar with their attendance PIN and see their overtime balance, how it is made up, vacation left and all their requests with status. Open requests are shown in orange on the shared calendar.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-09", area: "Odoo", status: "Live",
    title: "Calendar: Team overview for managers",
    summary: "Shared manager PIN opens one page with open requests to approve, overtime and vacation per employee, sick days and absences for the next 30 days. Every number links to the Odoo record.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-09", area: "Odoo", status: "Done",
    title: "Maintenance guide for the Goods Receipts app",
    summary: "Guide with where each part lives in Odoo, the safe way to change it, troubleshooting and the full code. Master install script brought in line with live." }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-10", area: "Odoo", status: "Done",
    title: "MFJ 4.0 Unisex grey booked (P00053, WH1/IN/00086)",
    summary: "499 delivered (L 134 of 135), 35 checked, 2 defective (S). 497 booked into stock. Backorder WH1/IN/00089 holds the 10 defective jackets; they are not received in Odoo because Holfelder removes them from the invoice and collects them.",
    link: "odoo/daily-report-2026-11-10/" },
  { date: "2026-11-10", area: "Odoo", status: "Done",
    title: "Quality reports for Holfelder (Women + Unisex, DE/EN)",
    summary: "IQ-brand reports with quantities, defects and photos: Women 8 not acceptable for sale, Unisex 2. Stored with P00053.",
    link: "odoo/p00053-holfelder-mfj4-receipt-2026-10-31/" },
  { date: "2026-11-10", area: "Odoo", status: "Open",
    title: "Two credit notes for one refund (#IQD-96451)",
    summary: "Refund done in Shopify and by hand in Odoo. The payout import (scheduled action 102) created a second credit note on 09.11. Decision for Patricia; team rule: refund in Shopify only.",
    link: "odoo/daily-report-2026-11-10/" },
  { date: "2026-11-10", area: "Odoo", status: "Open",
    title: "Posted invoices locked + lock date 31.10.2026",
    summary: "Legal background (GoBD, § 146 AO, § 14c UStG) and status: restriction tested in staging, waiting for Patricia's Option 1/2 and her OK for Lock Everything 31.10.2026 (no Hard Lock).",
    link: "odoo/daily-report-2026-11-10/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-10", area: "Odoo", status: "Live",
    title: "Sent invoices: Reset to Draft only for admins",
    summary: "Elena: Shopify Manager → User (Accounting Invoicing), Office without accounting rights. Once an invoice is posted and sent to the customer, only Patricia and Florian can reset or cancel it (group Invoice Posting Allowed, extension view, automation rule). Tested in production on RE/2026/05730 and RE/2026/05722. Lock date 31.10.2026 still pending.",
    link: "odoo/invoice-reset-lock/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-10", area: "Odoo", status: "Live",
    title: "Calendar: delivered goods + search",
    summary: "Delivered receipts stay on the warehouse calendar with the delivered pieces (one entry per order and day). Search by order, supplier, product or delivery note. My hours shows only the overtime balance.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-10", area: "Odoo", status: "Live",
    title: "Upcoming deliveries: arrived goods",
    summary: "New automation adds an arrived line for every validated purchase receipt, sets the card's arrival date and closes planned lines of fully received orders. Filled once for all receipts since 01.01.2026.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-11", area: "Odoo", status: "Live",
    title: "Team overview: Odoo vacation numbers + all approvals",
    summary: "Vacation left/entitlement now taken directly from Odoo (fixes wrong numbers caused by expired allocations). Clicking vacation opens the employee's request list. All pending approvals in one list: leave, allocation requests, overtime.",
    link: "odoo/wareneingaenge/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-13", area: "Odoo", status: "Live",
    title: "Automatic payment reminders",
    summary: "Florian's reminder plan built as scheduled action IQ - Daily payment reminders with 3 email templates (DE/EN, invoice PDF, online payment button). Only posted, sent, unpaid customer invoices from go-live on; each step once (chatter marker IQ-REMINDER-x); To-Do for Florian and Patricia after reminder 3. Standard follow-up levels stay non-automatic. Tested in staging on RE/2026/05541-05545, live in production 13.11.2026.",
    link: "odoo/payment-reminders/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-16", area: "Odoo", status: "Live",
    title: "Payment reminders: Patricia's three checks + dealer payment terms",
    summary: "Reminder rule extended in production: skip invoices with the 'No Follow-up' flag, use the due date of the receivable line instead of the invoice header, skip invoices covered by an open credit, and skip contacts tagged 'Keine Mahnung' (Bruno Fluri, CaniTess, Sprenger USA). Dealer terms agreed with Florian and set in Odoo and Shopify (company + location): Kallinger 15 days, Bruno Fluri / CaniTess / Sprenger USA 60 days; new payment term '60 Days' created. Proof in production: #IQD-99777 set to 15 Days automatically. Master data fixed: Kallinger VAT in Shopify (old owner Gernot vs current Jasmin), Tessa Otte personal VAT.",
    link: "odoo/payment-reminders/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-16", area: "Odoo", status: "Live",
    title: "Quality control on the TC22 + QC Dashboard",
    summary: "Server action IQ QC page: phone QC flow (OK per size with quantity, defects with photos and reason chips, label print on the Brother QL-800 via PrintNode), QC Dashboard, details, QC report, DE/EN; menu Goods Receipts -> QC Dashboard. Only purchase-order receipts listed. One-time import of the paper checks 11.-16.11. (Wintermantel 263 OK + 50 defects, Parka 90 OK + 4 defects, 78 photos). quality.check / quality.alert / attachments only, no new fields.",
    link: "odoo/quality-control/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-17", area: "Odoo", status: "Staging",
    title: "QC page: barcode scanning, safeguards, open receipts only, Hinweis, OK-Mengen button",
    summary: "TC22 barcode scanning with beep and big size; name required, double-scan guard, progress vs. receipt; QC only on open receipts (defects never booked); 'Hinweis - kein Defekt' for acceptable pieces; booking overview; new receipt button 'QC: OK-Mengen uebernehmen' (sets OK quantities, no validation). No new fields.",
    link: "odoo/quality-control/" },
  { date: "2026-11-17", area: "Odoo", status: "Staging",
    title: "Calendar opens the Goods Receipt card",
    summary: "Warehouse calendar entries, overdue box, monthly list and search now open the Goods Receipt card in the Goods Receipts app instead of the purchase order (fallback: purchase order).",
    link: "odoo/wareneingaenge/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-18", area: "Odoo", status: "Live",
    title: "QC page v19.1-v19.8: label length, PDF download, Brother RAW print",
    summary: "QC labels on the 62 mm Brother roll grow with the text; label PDF download without a printer; Brother RAW printing via a separate CUPS RAW queue; period and inspector filters; photo required before a defect is finished; phone layout.",
    link: "odoo/quality-control/" },
  { date: "2026-11-19", area: "Odoo", status: "Live",
    title: "QC page v19.9-v19.15: defect places on drawings, own drawings, open receipts to check",
    summary: "Tap the defect place on a jacket drawing (front/back/inside), guided steps, label with drawing, zipper reason chip, drawing by article number, 'Zeichnungen einrichten' (own drawing per product from tech packs: Wintermantel, Winter Parka, Hundesportweste 4.0), dashboard section 'Zu pruefen - offene Wareneingaenge'. No new fields.",
    link: "odoo/quality-control/" },
  { date: "2026-11-19", area: "Odoo", status: "Live",
    title: "Calendar: managers add planned deliveries",
    summary: "'+ Lieferung eintragen' with manager PIN: date, quantity, PO, supplier, product, note; saved as a delivery schedule line on the Goods Receipt card with chatter notes on card and PO; edit / arrived / delete for managers.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-20", area: "Odoo", status: "Staging",
    title: "QC page v19.16-v19.16.5: manager login, pack defects, handovers, admin-only delete",
    summary: "Manager login on the QC page (same PIN + session as the calendar, 30 min); drawing tools only for managers; new 'Defekte verpacken': scan pieces into numbered boxes, box label (Brother RAW/PDF), comparison Odoo vs boxes vs handed over per size, 'Fehlende in Odoo nachtragen'; handover entries and 'Karton abgegeben' (Holfelder took 8 + 2 MFJ 4.0); delete / late photos only for managers. Attachments only, no new fields.",
    link: "odoo/quality-control/" },
  { date: "2026-11-20", area: "Odoo", status: "Staging",
    title: "Calendar: link to the QC Dashboard",
    summary: "QC Dashboard link in the calendar's top menu; manager login shared between calendar and QC page.",
    link: "odoo/wareneingaenge/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-20", area: "Odoo", status: "Staging",
    title: "QC page v19.16.6-v19.16.8: clean report, manager edit, check completed, name first",
    summary: "QC report with logo, no links, no names, no notes, full photos, print only after photos are loaded, interim banner until a manager taps 'Pruefung abschliessen'; managers edit defects in the same screen as creating (no label print, change logged in the chatter); inspector name as first mandatory card; scanning detected even inside text fields; team password locked after 5 wrong tries. No new fields.",
    link: "odoo/quality-control/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-20", area: "Odoo", status: "Staging",
    title: "Calendar: 'Ware angekommen' for the warehouse + goods without purchase order",
    summary: "Warehouse reports arrived goods on the phone (name, delivery note photo/PDF, per size quantity on delivery note + counted, boxes, note) - saved on Goods Receipt card, PO and open receipt, nothing booked. Goods without PO: open orders of that supplier/product are shown first (no duplicates), then a card 'Ohne Bestellung' for managers. Booked planned deliveries no longer overdue. Phone header redesigned, line icons. No new fields.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-20", area: "Odoo", status: "Staging",
    title: "QC page v19.16.9-v19.16.10 + quick guides",
    summary: "Button 'Wareneingang melden' on the QC start page, line icons instead of emoji. Printable 2-page quick guides (German/English and English) for checking and packing defects.",
    link: "odoo/quality-control/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-23", area: "Odoo", status: "Staging",
    title: "Goods arrival simple + scanner, Goods Receipts column 'Ware angekommen', booking-only status, admin drag",
    summary: "Warehouse: products without order found by search or hand scanner, supplier optional, one clear saved screen, no role words. Goods Receipts: first column 'Ware angekommen' with To-Do for admins; 'Partly booked'/'Done' only through booking (new automation, admins may override); only Settings admins can drag cards. Calendar full width, header controls on the right. No new fields.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-23", area: "Odoo", status: "Staging",
    title: "My hours & vacation: request and withdraw time off",
    summary: "Employees request Vacation, Extra Hours, Sick Time Off or Unpaid from their own page (icon tiles with days/hours left, half days or hours, optional file). Creates a normal Odoo Time Off request (To Approve -> Second Approval -> Approved); open requests can be withdrawn. No new fields.",
    link: "odoo/wareneingaenge/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-23", area: "Odoo", status: "Staging",
    title: "QC page v19.18: supplier checks the goods himself (guest mode)",
    summary: "Manager switches one phone to a supplier (e.g. Holfelder). The supplier uses the normal check screen (scan, OK / defect with place, photo, label) only for articles of his open or booked deliveries - no dashboard, packing, calendar or other suppliers; end with manager PIN or automatically. Results count in the normal QC as 'Holfelder-Prüfung - Name', defect cards marked 'Lieferantenprüfung'; pieces taken ('Mitgenommen') per product on the dashboard. No new fields.",
    link: "odoo/quality-control/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-24", area: "Odoo", status: "Staging",
    title: "QC page v19.18d-e: supplier packs his defects + Brother labels for DK-44205",
    summary: "Supplier mode: 'Defekte verpacken' on the same phone - only his products, defects and own boxes (marked Holfelder-Pruefung), no reopening or handover. Brother QL-820NWB: defect and box labels as single-colour RAW for the new DK-44205 roll (fixes 'check roll type'), tested on the printer; system parameter iq.qc_brother_roll switches back to DK-22251. No new fields.",
    link: "odoo/quality-control/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-24", area: "Odoo", status: "Staging",
    title: "Calendar 'Ware angekommen' reads the delivery note",
    summary: "Uploading the Lieferschein (PDF or photo) fills the delivery-note quantities per size automatically; 'Gezählt = Lieferschein' button; still works without a delivery note. No new fields.",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-25", area: "Odoo", status: "Staging",
    title: "Goods Receipts: arrived vs. booked vs. QC",
    summary: "Size table shows Booked / Ordered plus Arrived (all reported batches, booked included) and Still expected; kanban cards get a QC line (checked · defect · open). Delivery schedule tab shows only planned deliveries with two new columns Delivery note / Counted, filled by every arrival report (new automation, 2 approved fields).",
    link: "odoo/wareneingaenge/" },
  { date: "2026-11-25", area: "Odoo", status: "Staging",
    title: "QC page v19.18f-p: defect status, filters, logo back to Odoo",
    summary: "Supplier quick defect, defect boxes moved in one transfer, 'Rest als OK markieren', 3-colour bars, defect status per size (in box · defect location · at partner · not packed) also in the report PDF, filter buttons All/Delivery/QC/Defects, IQ logo leads signed-in Odoo users back to Goods Receipts. Defect boxes now go to the internal location Wareneingang-Beanstandung (system parameter) instead of the write-off location.",
    link: "odoo/quality-control/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-11-26", area: "Shopify", status: "Live",
    title: "Black Friday 2026: -15% campaign + rollback runbook",
    summary: "Collection 'Black Friday – 15 % Rabatt', automatic 15% discount (27.11. 00:00 – 29.11. 23:59 CET, POS excluded), homepage banner, sale badges. Runbook with Monday 30.11. rollback checklist (discount expiry, homepage hero, tags, badges, checkout/Odoo test).",
    link: "shopify/black-friday-2026.html" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-12-15", area: "Odoo", status: "Live",
    title: "Automatic invoice PDFs on posted invoices and credit notes (no send)",
    summary: "Scheduled action 'IQ – Generate invoice PDFs (no send)' (hourly, 50 per run, from 01.10.2026) attaches the PDF to posted customer invoices/credit notes without one - no e-mail, is_move_sent untouched. 222 missing at go-live. Automation 'IQ – Mark auto PDF outdated when invoice is reset to draft': old PDF kept as _OUTDATED (audit trail blocks deleting), new PDF after posting. Export must ignore _OUTDATED.",
    link: "odoo/invoice-pdf-auto-attach-2026-12-15/" }
]);

window.IQ_LOG = (window.IQ_LOG || []).concat([
  { date: "2026-12-15", area: "Odoo", status: "Staging",
    title: "Invoice PDF: Lieferdatum / delivery date",
    summary: "New extension view 'IQ – Invoice: Lieferdatum' on commercial_invoice_ept.report_invoice_document_custom adds 'Lieferdatum/Delivery date' under Datum/Date (delivery_date, fallback invoice date). Tested on RE/2026/07175 in staging. Open: test invoice before shipping, production, decision what auto PDFs before shipping should show.",
    link: "odoo/invoice-delivery-date-2026-12-15/" }
]);
