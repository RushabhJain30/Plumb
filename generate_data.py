"""Generate SYNTHETIC support tickets and runbooks for Plumb.

All data is invented. No real company, client or person is represented.
Run from the project root:  python generate_data.py
Output: data/tickets.csv and data/runbooks/*.md
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)  # same data every run, so results are reproducible

ROOT = Path(__file__).parent
DATA = ROOT / "data"
RUNBOOKS = DATA / "runbooks"

# ---------------------------------------------------------------------------
# 1. Runbooks: short how-to articles a support engineer would follow.
# ---------------------------------------------------------------------------
RUNBOOK_TEXT = {
    "password_reset": ("Password reset", "Confirm the user's identity with the employee ID.\nReset the password in the user admin screen.\nTell the user to change it at first login."),
    "role_assignment": ("Role assignment request", "Check the role is on the approved role list.\nConfirm manager approval is attached to the ticket.\nAssign the role and tell the user to log in again."),
    "user_lock_unlock": ("Unlock a locked user", "Check the lock reason in the user admin screen.\nIf locked for failed logins, unlock and reset the password.\nIf locked by security, do not unlock; escalate to the security team."),
    "stuck_po_release": ("Stuck purchase order release", "Open the purchase order and check the release status.\nIf the approver is missing or on leave, assign the backup approver.\nRelease the order and confirm the status changed to released."),
    "goods_receipt_error": ("Goods receipt posting error", "Read the exact error message and the material number.\nCheck the purchase order is released and the quantity is not already received.\nIf the period is closed, ask finance to open it, then post again."),
    "invoice_posting_block": ("Invoice posting blocked", "Check the block reason on the invoice.\nA price or quantity mismatch means comparing the invoice with the purchase order and goods receipt.\nFix the difference or ask the buyer to approve the variance, then release the block."),
    "period_end_close": ("Period-end close checklist", "Confirm all goods receipts and invoices for the period are posted.\nRun the closing jobs in the agreed order.\nCheck the reconciliation report is zero before locking the period."),
    "payment_run_failure": ("Payment run failed", "Open the payment run log and find the failed items.\nCommon causes: missing bank details or a blocked vendor.\nCorrect the vendor data and rerun for the failed items only."),
    "sales_order_credit_block": ("Sales order credit block", "Check the customer's credit limit and open items.\nIf the customer paid, update the open items and release the block.\nOtherwise send to the credit manager for a decision."),
    "delivery_blocked": ("Delivery blocked", "Check the delivery block reason on the sales order.\nFor stock shortage, check the plant stock and any incoming purchase order.\nRemove the block once stock is confirmed."),
    "pricing_condition_missing": ("Missing pricing condition", "Check the price list for the material and customer group.\nIf no valid price exists, ask sales to confirm the price.\nMaintain the condition record and re-price the order."),
    "payroll_run_error": ("Payroll run error", "Read the error for the affected employee numbers.\nCheck the employee master data for missing bank or tax fields.\nCorrect the data and run payroll again for those employees only."),
    "leave_balance_correction": ("Leave balance correction", "Check the leave history for the employee.\nWith written HR approval, correct the balance and add a note.\nTell the employee the correction is done."),
    "transport_request_failed": ("Transport import failed", "Open the import log and read the first error.\nMost failures are a missing object that another request must come first.\nImport the missing request first, then retry."),
    "batch_job_failed": ("Batch job failed", "Open the job log and find the step that failed.\nCheck the input file or the system resources at that time.\nFix the cause and rerun the job once; do not rerun repeatedly."),
}

# ---------------------------------------------------------------------------
# 2. Ticket templates. Each one has the TRUE labels the system should find.
#    {user}, {code}, {po}, {plant}, {mat} are filled in with random values.
# ---------------------------------------------------------------------------
T = []  # (module, type, priority, runbook, [subject, body] variants, resolution)


def add(module, ttype, prio, runbook, variants, resolution):
    T.append((module, ttype, prio, runbook, variants, resolution))


add("Basis/Security", "access request", "P3", "password_reset", [
    ("Cannot login, forgot password", "Hi, I forgot my password and cannot login. User id {user}. Please reset."),
    ("Password expired", "my password has expired and the new one is not accepted. id {user}"),
], "Reset the password after identity check and ask the user to change it at first login.")
add("Basis/Security", "access request", "P3", "role_assignment", [
    ("Need access to finance report role", "Please give me the finance reporting role. My manager approved. user {user}"),
    ("Role request for procurement", "Need the buyer role to create purchase orders. Manager approval attached. {user}"),
], "Check the role is on the approved list, confirm manager approval, assign the role.")
add("Basis/Security", "error", "P2", "user_lock_unlock", [
    ("User locked", "My user {user} is locked, tried login many times. Need unlock urgently."),
    ("Account locked after leave", "Came back from leave and the account is locked. {user}"),
], "Check the lock reason, unlock and reset the password if it was failed logins.")
add("Materials Management", "error", "P2", "stuck_po_release", [
    ("PO {po} not getting released", "Purchase order {po} is stuck waiting for release. The approver is on leave."),
    ("Purchase order stuck in approval", "PO {po} has been pending approval for 3 days, supplier is waiting."),
], "Assign the backup approver and release the purchase order.")
add("Materials Management", "error", "P2", "goods_receipt_error", [
    ("GR posting error {code}", "Getting error {code} when posting goods receipt for PO {po}, material {mat}, plant {plant}."),
    ("Cannot post goods receipt", "Goods receipt fails for {mat}. Message says posting period closed. PO {po}"),
], "Check the PO is released and not already received; if the period is closed, ask finance to open it, then repost.")
add("Materials Management", "data fix", "P3", "goods_receipt_error", [
    ("Wrong quantity received", "We received 80 units but the system shows 100 for PO {po}. Please correct."),
], "Reverse the wrong receipt and post the correct quantity with a note.")
add("Finance", "error", "P2", "invoice_posting_block", [
    ("Invoice blocked for payment", "Vendor invoice for PO {po} is blocked, reason price difference. Need release."),
    ("Invoice cannot be posted {code}", "Error {code} on invoice posting. Amount differs from PO {po}."),
], "Compare invoice, PO and receipt; fix the difference or get buyer approval, then release the block.")
add("Finance", "how-to", "P4", "period_end_close", [
    ("Period end steps", "Can someone share the steps for period end closing for plant {plant}?"),
    ("How to close the month", "New in team. What is the order of jobs for month-end close?"),
], "Share the period-end close checklist and confirm postings are complete before closing.")
add("Finance", "error", "P1", "payment_run_failure", [
    ("Payment run failed", "Today's vendor payment run failed for 12 items, suppliers expecting payment today."),
    ("Payment run error {code}", "payment run stopped with {code}, bank details missing for some vendors"),
], "Open the run log, correct vendor bank data, rerun only the failed items.")
add("Sales and Distribution", "error", "P2", "sales_order_credit_block", [
    ("Sales order credit block", "Order for customer {user} is blocked on credit. Customer already paid yesterday."),
    ("Credit block on order", "Order blocked for credit limit, please release, customer cleared dues."),
], "Update open items, then release the block, or send to the credit manager.")
add("Sales and Distribution", "error", "P2", "delivery_blocked", [
    ("Delivery blocked", "Delivery for the sales order is blocked, customer is asking. Plant {plant}."),
    ("Cannot create delivery", "System will not let me create a delivery, says blocked. Material {mat}."),
], "Check the block reason and plant stock; remove the block once stock is confirmed.")
add("Sales and Distribution", "config change", "P3", "pricing_condition_missing", [
    ("No price found for material", "Sales order shows no price for {mat}, customer group retail."),
    ("Pricing condition missing {code}", "Getting {code}, pricing condition not found for new customer."),
], "Confirm the price with sales, maintain the condition record and re-price the order.")
add("HR", "error", "P1", "payroll_run_error", [
    ("Payroll error for employees", "Payroll run ended with errors for 5 employees. Salary day tomorrow."),
    ("Payroll run failing {code}", "payroll test run fails with {code}, tax data missing"),
], "Fix missing master data for the affected employees and rerun payroll for them only.")
add("HR", "data fix", "P3", "leave_balance_correction", [
    ("Leave balance wrong", "My leave balance shows 2 days but should be 9. HR approval mail attached. {user}"),
    ("Please correct leave balance", "Employee {user} balance did not carry forward after year end."),
], "With written HR approval, correct the balance and add a note.")
add("Basis/Security", "config change", "P3", "transport_request_failed", [
    ("Transport import failed", "Transport request failed in quality system with {code}. Need it for testing."),
], "Read the first error; import the missing prerequisite request, then retry.")
add("Basis/Security", "error", "P2", "batch_job_failed", [
    ("Nightly job failed", "The nightly batch job for stock update failed at step 3, {code}."),
    ("Batch job cancelled", "Job cancelled in the night, no output file. Please check."),
], "Find the failing step in the log, fix the cause and rerun once.")

# ---------------------------------------------------------------------------
# 3. Vague tickets: about 25% of tickets are deliberately unclear.
#    They still have a true label, but a human would have to ask questions.
# ---------------------------------------------------------------------------
VAGUE = [
    ("Not working", "it is not working again, please check urgently"),
    ("Issue", "getting some error, can someone look"),
    ("Help needed", "same problem as last week"),
    ("System slow or something wrong", "cannot do my work since morning"),
    ("Please check", "this order is wrong, fix it"),
]


def noisy(text):
    """Make text a little messy, like real tickets."""
    r = random.random()
    if r < 0.25:
        text = text.lower()
    if r > 0.8 and len(text) > 20:
        i = random.randrange(5, len(text) - 3)
        text = text[:i] + text[i + 1] + text[i] + text[i + 2:]  # swap two letters
    if random.random() < 0.2:
        text = text.rstrip(".")
    return text


def fill(s):
    return s.format(
        user=random.choice(["RJ" + str(random.randint(1000, 9999)), "EMP" + str(random.randint(100, 999))]),
        code=random.choice(["M7 021", "F5 702", "ME 083", "V1 104", "BP 227", "E 303", "RC 401"]),
        po="45" + str(random.randint(10000000, 99999999)),
        plant=random.choice(["P100", "P200", "P310"]),
        mat="MAT-" + str(random.randint(1000, 9999)),
    )


def make_tickets(n=200):
    rows = []
    start = datetime(2026, 9, 1, 8, 0)
    for i in range(1, n + 1):
        module, ttype, prio, runbook, variants, resolution = random.choice(T)
        subject, body = random.choice(variants)
        ambiguous = random.random() < 0.25
        if ambiguous:
            subject, body = random.choice(VAGUE)
        rows.append({
            "id": f"T{i:04d}",
            "created_at": (start + timedelta(hours=random.randint(0, 24 * 90))).isoformat(timespec="minutes"),
            "subject": noisy(fill(subject)),
            "body": noisy(fill(body)),
            "true_module": module,
            "true_priority": prio,
            "true_type": ttype,
            "true_runbook": runbook,
            "true_resolution": resolution,
            "ambiguous": int(ambiguous),
        })
    random.shuffle(rows)
    for k, row in enumerate(rows):
        row["split"] = "history" if k < 140 else "eval"  # 140 knowledge base, 60 held out
    return rows


def main():
    RUNBOOKS.mkdir(parents=True, exist_ok=True)
    for key, (title, steps) in RUNBOOK_TEXT.items():
        lines = [f"# {title}", "", "_Synthetic runbook for the Plumb demo._", ""]
        lines += [f"{n}. {s}" for n, s in enumerate(steps.split("\n"), 1)]
        (RUNBOOKS / f"{key}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    rows = make_tickets()
    with open(DATA / "tickets.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    hist = sum(r["split"] == "history" for r in rows)
    amb = sum(r["ambiguous"] for r in rows)
    print(f"tickets: {len(rows)} (history {hist}, eval {len(rows) - hist}), ambiguous {amb}")
    print(f"runbooks: {len(RUNBOOK_TEXT)} written to {RUNBOOKS}")


if __name__ == "__main__":
    main()