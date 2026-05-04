from ametcom2_backend.settings import IP_SERVER_SMTP, ADRESSE_EMAIL, PASSWORD_EMAIL
from utils.alarme import ajout_alarme
import imaplib, email, re

def read_unseen_emails():
    try:
        imap = imaplib.IMAP4_SSL(IP_SERVER_SMTP)
        imap.login(ADRESSE_EMAIL, PASSWORD_EMAIL)
        _, received = imap.select("INBOX")
        _, received = imap.search(None, '(UNSEEN)')
        received = received[0].split(b" ")
        for i in received:
            if i != b'':
                res, msg = imap.fetch(i, "(RFC822)")
                for response in msg:
                    if isinstance(response, tuple):
                        msg = email.message_from_bytes(response[1])
                        if msg.is_multipart():
                            for part in msg.walk():
                                content_type = part.get_content_type()
                                content_disposition = str(part.get("Content-Disposition"))
                                try:
                                    body = part.get_payload(decode=True).decode()
                                except:
                                    pass
                                if content_type == "text/plain" and "attachment" not in content_disposition:
                                    matcher = re.search("\(reason:.*550.*\)", body)
                                    if matcher:
                                        ajout_alarme(None, matcher.group(0), "alarme")
                        else:
                            content_type = msg.get_content_type()
                            body = msg.get_payload(decode=True).decode()
                            if content_type == "text/plain":
                                matcher = re.search("\(reason:.*550.*\)", body)
                                if matcher:
                                    ajout_alarme(None, matcher.group(0), "alarme")
        imap.close()
        imap.logout()
    except Exception as e:
        print(e, flush=True)