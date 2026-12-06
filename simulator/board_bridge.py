"""Manually selected USB-C port. No discovery, flashing or external services."""

import argparse, base64, json, time, urllib.request


def relay(url, board, action, **fields):
    b = json.dumps(dict(board=board, action=action, **fields)).encode()
    req = urllib.request.Request(
        url + "/api/board", b, {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.load(r)


def command(link, line):
    link.write((line + "\n").encode())
    return link.readline().decode("ascii", "replace").strip()


def exchange(link, api):
    status = command(link, "STATUS").split()
    if len(status) != 5 or status[0] != "RADIO":
        return
    if status[4] != "-" and api("heard", id=status[4]).get("ok"):
        command(link, "RACK " + status[4])
    if int(status[2]):
        head = command(link, "FETCH").split()
        if len(head) != 3 or head[0] != "NOTE":
            return
        id = head[1]
        size = int(head[2])
        if not 3244 <= size <= 960044:
            raise ValueError("Unexpected audio length")
        data = link.read(size)
        if len(data) != size:
            raise OSError("Incomplete USB transfer")
        if api("push", id=id, wav=base64.b64encode(data).decode()).get("ack") == id:
            command(link, "ACK " + id)
    msg = api("pull")
    if msg:
        data = base64.b64decode(msg["wav"], validate=True)
        sender = ("Dad", "Mom", "Ask").index(msg["who"])
        ready = command(link, f"PUT {msg['tag']} {len(data)} {sender}")
        if ready == "READY":
            link.write(data)
            ready = link.readline().decode().strip()
        if ready in ("HAVE", "OK"):
            api("stored", id=msg["id"])


if __name__ == "__main__":
    import serial

    p = argparse.ArgumentParser()
    p.add_argument("--port", required=True)
    p.add_argument("--board", required=True)
    p.add_argument("--relay-port", default=18773, type=int)
    a = p.parse_args()
    url = f"http://127.0.0.1:{a.relay_port}"
    with serial.Serial(a.port, 115200, timeout=12, write_timeout=15) as link:
        while True:
            exchange(link, lambda action, **kv: relay(url, a.board, action, **kv))
            time.sleep(0.8)
