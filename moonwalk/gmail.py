# Gmail authentication and message workers.

from google.oauth2.credentials import Credentials
from email.message import EmailMessage
from google_auth_oauthlib.flow import InstalledAppFlow
from PySide6.QtCore import QThread
from google.auth.transport.requests import Request
from PySide6.QtCore import Signal
import base64
import email.utils
from googleapiclient.discovery import build as gbuild
from .config import CREDS_FILE, GMAIL_SCOPES, TOKEN_FILE

def get_gmail_service():
    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), GMAIL_SCOPES)
        if not creds.has_scopes(GMAIL_SCOPES):
            creds = None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDS_FILE.exists():
                raise FileNotFoundError(f"{CREDS_FILE} introuvable")
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDS_FILE), GMAIL_SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return gbuild("gmail", "v1", credentials=creds, cache_discovery=False)

class GmailWorker(QThread):
    done = Signal(list)
    error = Signal(str)

    def run(self):
        try:
            svc = get_gmail_service()
            resp = svc.users().messages().list(userId="me", q="newer_than:7d", maxResults=25).execute()
            out = []
            for m in resp.get("messages", []):
                full = svc.users().messages().get(
                    userId="me", id=m["id"], format="metadata",
                    metadataHeaders=["From", "Subject", "Message-ID"],
                ).execute()
                h = {x["name"].lower(): x["value"] for x in full["payload"]["headers"]}
                name, addr = email.utils.parseaddr(h.get("from", ""))
                out.append({
                    "thread": full["threadId"],
                    "name": name or addr or "?",
                    "addr": addr,
                    "subject": h.get("subject", ""),
                    "snippet": full.get("snippet", ""),
                    "unread": "UNREAD" in full.get("labelIds", []),
                    "msgid": h.get("message-id", ""),
                })
            self.done.emit(out)
        except Exception as e:
            self.error.emit(str(e))

class SendWorker(QThread):
    done = Signal()
    error = Signal(str)

    def __init__(self, mail, body):
        super().__init__()
        self.mail = mail
        self.body = body

    def run(self):
        try:
            if not self.mail["addr"]:
                raise ValueError("adresse introuvable")
            svc = get_gmail_service()
            msg = EmailMessage()
            msg["To"] = self.mail["addr"]
            subj = self.mail["subject"] or ""
            if not subj.lower().startswith("re:"):
                subj = "Re: " + subj if subj else "Re:"
            msg["Subject"] = subj
            if self.mail["msgid"]:
                msg["In-Reply-To"] = self.mail["msgid"]
                msg["References"] = self.mail["msgid"]
            msg.set_content(self.body)
            raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            svc.users().messages().send(userId="me", body={"raw": raw, "threadId": self.mail["thread"]}).execute()
            self.done.emit()
        except Exception as e:
            self.error.emit(str(e))
