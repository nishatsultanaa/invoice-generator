"""
Invoice Generator System
Python + Streamlit + ReportLab + File Handling

Modules:
1. Login Module
2. Signup Module
3. Invoice Module (with GST calculation)
4. PDF Generator Module
5. Data Storage Module (users.txt, invoices.txt)
"""

import streamlit as st
import os
import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT

# ----------------------------------------------------------------------
# FILE PATHS  (File Handling Module)
# ----------------------------------------------------------------------
USERS_FILE = "users.txt"
INVOICES_FILE = "invoices.txt"


def init_files():
    """Create the data files if they do not already exist."""
    if not os.path.exists(USERS_FILE):
        open(USERS_FILE, "w", encoding="utf-8").close()
    if not os.path.exists(INVOICES_FILE):
        open(INVOICES_FILE, "w", encoding="utf-8").close()


# ----------------------------------------------------------------------
# LOGIN / SIGNUP MODULE
# ----------------------------------------------------------------------
def load_users():
    """Read users.txt -> {username: password}"""
    users = {}
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            username, password = line.split(",", 1)
            users[username] = password
    return users


def signup_user(username, password):
    users = load_users()
    if username in users:
        return False, "Username already exists. Please login instead."
    with open(USERS_FILE, "a", encoding="utf-8") as f:
        f.write(f"{username},{password}\n")
    return True, "Signup successful! Please login."


def authenticate_user(username, password):
    users = load_users()
    if username in users and users[username] == password:
        return True
    return False


# ----------------------------------------------------------------------
# INVOICE STORAGE MODULE
# ----------------------------------------------------------------------
def save_invoice(record: dict):
    """Append one invoice as a single CSV-style line in invoices.txt"""
    line = (
        f"{record['invoice_no']}|{record['date']}|{record['company_name']}|"
        f"{record['customer_name']}|{record['items_summary']}|"
        f"{record['subtotal']:.2f}|{record['gst_percent']}|"
        f"{record['gst_amount']:.2f}|{record['total']:.2f}\n"
    )
    with open(INVOICES_FILE, "a", encoding="utf-8") as f:
        f.write(line)


def get_next_invoice_number():
    """Count existing invoice lines to generate the next invoice number."""
    if not os.path.exists(INVOICES_FILE):
        return 1
    with open(INVOICES_FILE, "r", encoding="utf-8") as f:
        count = sum(1 for line in f if line.strip())
    return count + 1


# ----------------------------------------------------------------------
# PDF GENERATOR MODULE
# ----------------------------------------------------------------------
def generate_invoice_pdf(company, customer, items, subtotal, gst_percent,
                          gst_amount, total, invoice_no, date):
    """Builds a professional invoice PDF in memory and returns the bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        topMargin=20 * mm, bottomMargin=20 * mm,
        leftMargin=18 * mm, rightMargin=18 * mm
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleStyle", parent=styles["Heading1"],
        alignment=TA_CENTER, fontSize=20, spaceAfter=4
    )
    normal = styles["Normal"]
    right_style = ParagraphStyle("Right", parent=normal, alignment=TA_RIGHT)

    elements = []

    # Header
    elements.append(Paragraph(company["name"], title_style))
    elements.append(Paragraph(company["address"], normal))
    if company.get("gst_no"):
        elements.append(Paragraph(f"GSTIN: {company['gst_no']}", normal))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph("<b>INVOICE</b>", styles["Heading2"]))
    elements.append(Paragraph(f"Invoice No: {invoice_no}", normal))
    elements.append(Paragraph(f"Date: {date}", normal))
    elements.append(Spacer(1, 8))

    # Bill To
    elements.append(Paragraph("<b>Bill To:</b>", normal))
    elements.append(Paragraph(customer["name"], normal))
    elements.append(Paragraph(customer["address"], normal))
    if customer.get("phone"):
        elements.append(Paragraph(f"Phone: {customer['phone']}", normal))
    elements.append(Spacer(1, 14))

    # Items table
    table_data = [["#", "Product", "Qty", "Price (₹)", "Amount (₹)"]]
    for idx, item in enumerate(items, start=1):
        amount = item["qty"] * item["price"]
        table_data.append([
            str(idx), item["name"], str(item["qty"]),
            f"{item['price']:.2f}", f"{amount:.2f}"
        ])

    item_table = Table(table_data, colWidths=[20, 200, 50, 80, 90])
    item_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2E4053")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(item_table)
    elements.append(Spacer(1, 14))

    # Totals table
    totals_data = [
        ["Subtotal", f"₹ {subtotal:.2f}"],
        [f"GST ({gst_percent}%)", f"₹ {gst_amount:.2f}"],
        ["Total Amount", f"₹ {total:.2f}"],
    ]
    totals_table = Table(totals_data, colWidths=[100, 100], hAlign="RIGHT")
    totals_table.setStyle(TableStyle([
        ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
        ("LINEABOVE", (0, 2), (-1, 2), 1, colors.black),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(totals_table)
    elements.append(Spacer(1, 30))
    elements.append(Paragraph("Thank you for your business!", right_style))

    doc.build(elements)
    buffer.seek(0)
    return buffer


# ----------------------------------------------------------------------
# STREAMLIT APP / SESSION MANAGEMENT
# ----------------------------------------------------------------------
st.set_page_config(page_title="Invoice Generator System", page_icon="🧾", layout="centered")
init_files()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""


def logout():
    st.session_state.logged_in = False
    st.session_state.username = ""


# ----------------------------------------------------------------------
# LOGIN / SIGNUP SCREENS
# ----------------------------------------------------------------------
def login_signup_screen():
    st.title("🧾 Invoice Generator System")
    tab_login, tab_signup = st.tabs(["Login", "Signup"])

    with tab_login:
        st.subheader("User Login")
        login_user = st.text_input("Username / Email", key="login_user")
        login_pass = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login"):
            if authenticate_user(login_user, login_pass):
                st.session_state.logged_in = True
                st.session_state.username = login_user
                st.success("Login successful!")
                st.rerun()
            else:
                st.error("Invalid username or password.")

    with tab_signup:
        st.subheader("New User Registration")
        new_user = st.text_input("Choose a Username / Email", key="signup_user")
        new_pass = st.text_input("Choose a Password", type="password", key="signup_pass")
        confirm_pass = st.text_input("Confirm Password", type="password", key="signup_confirm")
        if st.button("Signup"):
            if not new_user or not new_pass:
                st.error("Username and password cannot be empty.")
            elif new_pass != confirm_pass:
                st.error("Passwords do not match.")
            else:
                ok, msg = signup_user(new_user, new_pass)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)


# ----------------------------------------------------------------------
# INVOICE SCREEN
# ----------------------------------------------------------------------
def invoice_screen():
    st.sidebar.write(f"Logged in as **{st.session_state.username}**")
    if st.sidebar.button("Logout"):
        logout()
        st.rerun()

    st.title("🧾 Create Invoice")

    # ---- Company Details ----
    st.subheader("Company Details")
    col1, col2 = st.columns(2)
    with col1:
        company_name = st.text_input("Company Name", "My Company Pvt. Ltd.")
        company_gst = st.text_input("Company GSTIN (optional)", "")
    with col2:
        company_address = st.text_area("Company Address", "123 Business Street, City, State", height=80)

    # ---- Customer Details ----
    st.subheader("Customer Details")
    col3, col4 = st.columns(2)
    with col3:
        customer_name = st.text_input("Customer Name")
        customer_phone = st.text_input("Customer Phone (optional)")
    with col4:
        customer_address = st.text_area("Customer Address", height=80)

    # ---- Product Details (multiple items) ----
    st.subheader("Product Details")
    if "invoice_items" not in st.session_state:
        st.session_state.invoice_items = [{"name": "", "qty": 1, "price": 0.0}]

    for i, item in enumerate(st.session_state.invoice_items):
        c1, c2, c3, c4 = st.columns([3, 1, 1.5, 0.5])
        with c1:
            item["name"] = st.text_input(f"Product {i+1}", item["name"], key=f"name_{i}")
        with c2:
            item["qty"] = st.number_input("Qty", min_value=1, value=item["qty"], key=f"qty_{i}")
        with c3:
            item["price"] = st.number_input("Price (₹)", min_value=0.0, value=item["price"], key=f"price_{i}")
        with c4:
            if len(st.session_state.invoice_items) > 1 and st.button("✖", key=f"remove_{i}"):
                st.session_state.invoice_items.pop(i)
                st.rerun()

    if st.button("+ Add another product"):
        st.session_state.invoice_items.append({"name": "", "qty": 1, "price": 0.0})
        st.rerun()

    # ---- GST ----
    st.subheader("GST")
    gst_percent = st.selectbox("GST %", [0, 5, 12, 18, 28], index=3)

    # ---- Calculations ----
    valid_items = [it for it in st.session_state.invoice_items if it["name"].strip()]
    subtotal = sum(it["qty"] * it["price"] for it in valid_items)
    gst_amount = subtotal * gst_percent / 100
    total = subtotal + gst_amount

    st.markdown("---")
    st.write(f"**Subtotal:** ₹ {subtotal:.2f}")
    st.write(f"**GST ({gst_percent}%):** ₹ {gst_amount:.2f}")
    st.write(f"### Total: ₹ {total:.2f}")
    st.markdown("---")

    if st.button("Generate Invoice", type="primary"):
        if not customer_name or not valid_items:
            st.error("Please enter customer name and at least one product.")
        else:
            invoice_no = get_next_invoice_number()
            date_str = datetime.now().strftime("%Y-%m-%d %H:%M")

            items_summary = "; ".join(
                f"{it['name']} x{it['qty']} @₹{it['price']}" for it in valid_items
            )

            record = {
                "invoice_no": invoice_no,
                "date": date_str,
                "company_name": company_name,
                "customer_name": customer_name,
                "items_summary": items_summary,
                "subtotal": subtotal,
                "gst_percent": gst_percent,
                "gst_amount": gst_amount,
                "total": total,
            }
            save_invoice(record)

            pdf_buffer = generate_invoice_pdf(
                company={"name": company_name, "address": company_address, "gst_no": company_gst},
                customer={"name": customer_name, "address": customer_address, "phone": customer_phone},
                items=valid_items,
                subtotal=subtotal,
                gst_percent=gst_percent,
                gst_amount=gst_amount,
                total=total,
                invoice_no=invoice_no,
                date=date_str,
            )

            st.success(f"Invoice #{invoice_no} generated and saved successfully!")
            st.download_button(
                label="⬇ Download Invoice PDF",
                data=pdf_buffer,
                file_name=f"invoice_{invoice_no}.pdf",
                mime="application/pdf",
            )


# ----------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------
def main():
    if not st.session_state.logged_in:
        login_signup_screen()
    else:
        invoice_screen()


if __name__ == "__main__":
    main()