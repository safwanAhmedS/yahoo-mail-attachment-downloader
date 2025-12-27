import imaplib
import email
import os
from email.header import decode_header
import re

EMAIL = "your_email_here"
PASSWORD = "your_password_here"
SAVE_DIR = r"E:\Safwan\DPR_PDFs"

os.makedirs(SAVE_DIR, exist_ok=True)

IMAP_SERVER = "imap.mail.yahoo.com"
IMAP_PORT = 993

KEYWORDS = ["DPR"]

def sanitize_filename(name):
    name = re.sub(r'[<>:"/\\|?*\r\n]', "_", name)
    return name.strip()

mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
mail.login(EMAIL, PASSWORD)

status, _ = mail.select('"Sent"')
if status != "OK":
    mail.select('"Sent Items"')

search_criteria = '(SINCE "01-Sep-2025" BEFORE "25-Nov-2025")'
status, data = mail.search(None, search_criteria)

if status != "OK" or not data[0]:
    print("No emails found in the date range.")
    mail.logout()
    exit()

print(f"Emails in date range: {len(data[0].split())}")

for msg_num in data[0].split():
    status, msg_data = mail.fetch(msg_num, "(RFC822)")
    if status != "OK":
        continue

    msg = email.message_from_bytes(msg_data[0][1])

    # Decode subject
    subject = msg.get("Subject", "")
    decoded_subject, encoding = decode_header(subject)[0]
    if isinstance(decoded_subject, bytes):
        decoded_subject = decoded_subject.decode(encoding or "utf-8", errors="ignore")

    # Get body text
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                try:
                    body += part.get_payload(decode=True).decode(errors="ignore")
                except:
                    continue
    else: 
        try:
            body = msg.get_payload(decode=True).decode(errors="ignore")
        except:
            body = ""

    # Check keywords
    content = (decoded_subject + " " + body).lower()
    if not all(k.lower() in content for k in KEYWORDS):
        continue

    # Walk attachments
    for part in msg.walk():
        if part.get_content_maintype() == "multipart":
            continue
        if part.get("Content-Disposition") is None:
            continue

        filename = part.get_filename()
        if not filename:
            continue

        decoded_name, encoding = decode_header(filename)[0]
        if isinstance(decoded_name, bytes):
            decoded_name = decoded_name.decode(encoding or "utf-8", errors="ignore")

        if not decoded_name.lower().endswith(".pdf"):
            continue

        safe_name = sanitize_filename(decoded_name)
        file_path = os.path.join(SAVE_DIR, safe_name)

        try:
            with open(file_path, "wb") as f:
                f.write(part.get_payload(decode=True))
            print(f"Downloaded: {safe_name}")
        except Exception as e:
            print(f"Failed to save {safe_name}: {e}")

mail.logout()
print("PDF download completed from emails matching keywords.")
