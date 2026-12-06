"""Local double for the WhatsApp Cloud messages contract. Contacts are aliases."""

CONTACTS = {"Dad": "local-dad", "Mom": "local-mom"}


def outbound(note_id, who):
    return {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": CONTACTS[who],
        "type": "audio",
        "audio": {"id": "local-media-" + note_id},
    }


def accept(local_db, req, note_id):
    if req.get("to") not in CONTACTS.values() or req.get("type") != "audio":
        raise ValueError("Unknown family route")
    provider = "local-wa-" + note_id
    local_db.execute(
        "insert or ignore into receipts values(?,?,?)", (note_id, provider, req["to"])
    )
    return {"messaging_product": "whatsapp", "messages": [{"id": provider}]}


def incoming(payload):
    """Map a local text/audio webhook to the two parent identities."""
    identities = {v: k for k, v in CONTACTS.items()}
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") != "messages":
                continue
            for m in change.get("value", {}).get("messages", []):
                if m.get("from") in identities and m.get("type") in ("text", "audio"):
                    yield identities[m["from"]], m


def local_reply(id, who, text):
    msg = {"id": id, "from": CONTACTS[who], "type": "text", "text": {"body": text}}
    return {
        "object": "whatsapp_business_account",
        "entry": [{"changes": [{"field": "messages", "value": {"messages": [msg]}}]}],
    }


def contact_number(who):
    """Resolve the same private family address for delivery and callbacks."""
    import json, os, re

    contact_key = {"Mom": "POCKET_MOM_E164", "Dad": "POCKET_DAD_E164"}[who]
    number = os.environ.get(contact_key)
    if not number:
        from paths import data_directory
        store = data_directory()
        address_book = store / "contacts.json"
        if address_book.is_file():
            number = json.loads(address_book.read_text()).get(who)
    return (
        number
        if isinstance(number, str) and re.fullmatch(r"\+[1-9]\d{6,14}", number)
        else ""
    )


def live_request(who, message, *, media_id=None, correlation=None):
    """Resolve a server-owned contact and construct the Cloud API request."""
    import json, os, urllib.request

    number = contact_number(who)
    sender = os.environ.get("POCKET_WA_SENDER", "")
    token = os.environ.get("POCKET_WA_TOKEN", "")
    if not (number and sender.isdigit() and token):
        raise ValueError("Configure the WhatsApp sender and family contact")
    payload = {
        "messaging_product": "whatsapp",
        "to": number[1:],
        "type": "text",
        "text": {"body": message},
    }
    if correlation:
        payload["biz_opaque_callback_data"] = correlation
    if media_id:
        payload.pop("text")
        payload.update(type="audio", audio={"id": media_id})
    return urllib.request.Request(
        f"https://graph.facebook.com/v27.0/{sender}/messages",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
        },
    )


def submit(request):
    import json, urllib.request

    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)["messages"][0]["id"]
