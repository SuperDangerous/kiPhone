# Family gateway and cellular relay

## Private family mailbox

The keyboard simulator runs its worker process through `python3 simulator/launch.py --no-open`. The optional TLS gateway uses the same `KIPHONE_DATA` directory and provides a separate parent web page at `/family`. This page accepts a private parent key, plays the handset’s messages and records replies. It keeps the entered key in tab memory. The Mom, Dad and handset credentials have separate permissions. A parent can reach their own mailbox with the virtual handset powered off. The gateway binds to loopback by default.

Start both processes under the same account and storage path. The example assumes a private directory, a valid certificate for the relay hostname and its private key. The credentials command creates a mode-0600 file and refuses to overwrite existing credentials. Enter the appropriate parent key locally in the parent browser. Keep the handset key on the handset and keep the entire credentials file on the server.

```sh
python3 simulator/launch.py --no-open
python3 simulator/gateway.py --init --credentials /path/to/private/family-keys.json
python3 simulator/gateway.py --credentials /path/to/private/family-keys.json \
  --cert /path/to/private/relay-chain.pem --key /path/to/private/relay-key.pem
```

For deployment, use a reachable TLS hostname with a certificate the handset trusts. Forward only the gateway service. The simulator’s control and test endpoints belong on the Mac’s loopback interface. The local TLS tests exercised certificate trust, hostname matching, scope checks, duplicate uploads and lost acknowledgements. No public endpoint or production credential was installed.

## H707 cellular provisioning

The cellular build uses the board-specific TinyGSM fork, validates the relay certificate and hostname, and requires valid network time. Its modem task streams queued audio without using USB for data. Provision only the handset credential, APN and CA. The helper builds a private LittleFS image outside the source tree. It never flashes the board. Use the same PlatformIO core directory as the board build.

```sh
python3 firmware/provision.py --credentials /path/to/private/family-keys.json \
  --ca /path/to/private/relay-ca.pem --host kiphone.example.org --port 443 \
  --apn your-carrier-apn --output /path/to/private/handset-filesystem.bin
```

The fresh-board filesystem image goes at `0x610000` in place of the ZIP's generic LittleFS image. The LTE build requires the network endpoint and valid APN. Test first on USB power with the antenna fitted, then repeat on battery with USB removed. Send a note, disconnect the network during a second note, reconnect, hear a parent voice, reply, and verify one receipt per ID in the parent inbox. Finally compare actual time-to-first-sound, time-to-parent and standby current. Local integration testing reached a trusted local TLS endpoint. Carrier registration, TLS over the modem and a full untethered exchange still require the hardware.

## Optional WhatsApp adapter

The Mac handset defaults to local delivery. The provider worker runs only when the relay is explicitly configured with `KIPHONE_TRANSPORT=whatsapp`. Configure the provider worker and gateway in their private service environments. Set `KIPHONE_WA_SENDER` to the business phone number ID, `KIPHONE_WA_TOKEN` to the access token, `KIPHONE_WA_SECRET` to the app secret and `KIPHONE_WA_VERIFY` to the webhook verification token. The family address book uses `KIPHONE_MOM_E164` and `KIPHONE_DAD_E164` or private entries in the data directory. The signed callback at `/v1/whatsapp` checks the business sender and family contact, opens the parent’s service window, queues received media and reconciles sent, delivered and read statuses.

A family inbox recording persists independently of WhatsApp. Inside the service window the adapter uploads an Opus voice note and submits its media ID. Outside the window it waits for the parent to message the business. A lost response after submission is held for receipt reconciliation. An explicit rejection can be retried from the adult bench after correction. Provider-contract tests used synthetic tokens, mock media submission and signed fixtures. Actual business-account approval, callback reachability, family opt-in and live WhatsApp delivery remain open. [Meta webhook verification](https://developers.facebook.com/docs/graph-api/webhooks/getting-started/)
