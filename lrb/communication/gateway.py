"""The only file that talks to the SMS provider. SMS_BACKEND = "console" (default) | "africastalking"."""
import json
import logging
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings

logger = logging.getLogger(__name__)


class SmsError(Exception):
    pass


def send_sms(*, phone: str, body: str) -> str:
    """Returns the provider's message id, or raises SmsError."""
    if getattr(settings, "SMS_BACKEND", "console") != "africastalking":
        logger.info("SMS (console) to %s: %s", phone, body)
        return "console"

    username, sender = settings.AT_USERNAME, getattr(settings, "AT_SENDER_ID", "")
    headers = {"apiKey": settings.AT_API_KEY, "Accept": "application/json"}
    if username == "sandbox":  # the sandbox uses the older form-encoded endpoint
        url = "https://api.sandbox.africastalking.com/version1/messaging"
        data = {"username": username, "to": phone, "message": body, **({"from": sender} if sender else {})}
        payload = urlencode(data).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    else:
        url = "https://api.africastalking.com/version1/messaging/bulk"
        data = {"username": username, "phoneNumbers": [phone], "message": body,
                **({"senderId": sender} if sender else {})}
        payload = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"

    try:
        with urlopen(Request(url, data=payload, headers=headers), timeout=15) as response:
            recipient = json.load(response)["SMSMessageData"]["Recipients"][0]
    except (OSError, ValueError, KeyError, IndexError) as exc:
        # The provider may or may not have accepted it, so this is never retried automatically.
        raise SmsError("No clear answer from the SMS provider. Check before resending.") from exc
    if recipient.get("statusCode") not in (100, 101, 102):
        raise SmsError(str(recipient.get("status", "Rejected"))[:200])
    return str(recipient.get("messageId", ""))[:100]
