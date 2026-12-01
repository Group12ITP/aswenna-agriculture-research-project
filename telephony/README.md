# Aswanna Sinhala advisory calls

This first build rings one configured officer when available. Outside their weekly hours, during a pause, or after an unanswered ring, Asterisk sends the caller to the Sinhala call worker. The worker confirms acreage or hectares before giving a cultivation cash-cost estimate or a supported seed range. Other agricultural questions ask the caller to speak to an officer. Sinhala copy and listening quality are pending farmer and officer review.

## Test in a browser

With the voice model and both Python environments installed, run this from the repository root:

```powershell
.\.venv-voice\Scripts\python.exe -m profit_engine.call_preview
```

Open `http://127.0.0.1:8716`. Wait for **Sinhala voice ready**, then select **Start test call**. Record a question, upload an audio clip, or type in Sinhala. **Use sample question** fills in a seed question. Send it and then send or say `ඔව්` after the agent asks you to confirm the acreage. The preview plays 8 kHz audio and shows the recognized words alongside the reply. The preview already runs SinhalaVITS on port `8717`. To use it with the phone gateway, leave the preview open and set `CALL_SINHALA_TTS_URL=http://127.0.0.1:8717/tts` before starting the gateway.

## Officer setup

1. Start the existing Aswanna backend and the standalone client. Sign in using an officer account provisioned by a trusted database administrator. The standalone client has a login form. The integrated client opens the shared farmer workspace in its current configuration.
2. Open **Call availability**. Select the days and times the officer can take calls in Sri Lanka time. The 30- and 60-minute pause buttons route new calls to the assistant immediately and expire automatically. Clearing a pause immediately resumes the weekly schedule.
3. Set `CALL_ROUTING_OFFICER_ID` to that officer's Aswanna user ID on the Express server. Set the same random `CALL_ROUTING_TOKEN` in both the Express and Asterisk service environments. Use a private link. For a field deployment, review existing staff accounts because public signup previously took the requested role.

CONFIRM WITH DoA which officer, crops, locations, and survey or calendar references are approved for the study. Call availability defaults to the assistant until the configured officer saves working hours.

### Use Call availability in the main Aswanna app

Build the embedded client with `npm --prefix Aswanna run build:integrated`. Start the main API and frontend using the repository [run instructions](../README.md#run-the-integrated-application). Open **Call availability** in the main app sidebar and sign in with an officer account. The officer sign-in has its own browser session, so you can return to farm records and reopen availability without signing in again in that browser tab.

For a local demo with the main app's database, set `ASWANNA_LOCAL_CALL_OFFICER=on` before first starting the main API. The launcher saves the test sign-in in `.runtime/aswanna/call-officer.json` and keeps the account and routing choice for later local starts. With the local voice services and Docker running, use this from the workspace root:

```powershell
.\telephony\start-local-sip.ps1 -Integrated
```

If `7000` is still running in the officer lab, stop the test container with `docker stop aswanna-private-sip` before switching. **Call availability** in the main app now controls the local SIP extension. With an empty schedule, the Sinhala agent answers.

For a real installation, configure `CALL_ROUTING_OFFICER_ID` with the selected officer's Aswanna user ID and set the same `CALL_ROUTING_TOKEN` for the main API and Asterisk. Use the private main API endpoint `/api/aswanna/call-availability/route`. CONFIRM WITH DoA which officer will receive calls and which hours apply.

## Local voice services

Use a dedicated Python environment for the Dialog/UoM SinhalaVITS checkpoint. The [model repository](https://huggingface.co/dialoglk/SinhalaVITS-TTS-F1/tree/0a695a76ebcdb8b0cfb73e49b37814e67d1e893c) contains `Nipunika_210000.pth`, `Nipunika_config.json`, and `romanizer.py`. Use the published assets from the Dialog repository because the checkpoint and Python romanizer are trusted executable inputs.

Install the runtime and download the pinned model from the repository root. This example uses matching CPU PyTorch and TorchAudio builds. Install the Hugging Face CLI first if `hf` is unavailable.

```powershell
python -m venv .runtime/call-voice-env
.runtime/call-voice-env/Scripts/python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0 torchaudio==2.8.0
.runtime/call-voice-env/Scripts/python.exe -m pip install coqui-tts==0.28.0 fastapi uvicorn
hf download dialoglk/SinhalaVITS-TTS-F1 Nipunika_210000.pth Nipunika_config.json romanizer.py --revision 0a695a76ebcdb8b0cfb73e49b37814e67d1e893c --local-dir .runtime/call-sinhalavits
```

From the repository root, set `CALL_SINHALAVITS_DIR` to the folder containing the model files. On Windows with a standalone Python environment, for example:

```powershell
$env:CALL_SINHALAVITS_DIR = (Resolve-Path '.runtime/call-sinhalavits').Path
.runtime/call-voice-env/Scripts/python.exe -m uvicorn profit_engine.call_neural_voice:app --host 127.0.0.1 --port 8716
```

Set `CALL_TTS_CUDA=1` to enable a compatible CUDA setup. Wait for Uvicorn to report that startup is complete. Then start the AudioSocket worker in the existing voice environment, which needs the local Sinhala recognition model from [VOICE_INPUT.md](../VOICE_INPUT.md).

```powershell
.venv-voice/Scripts/python.exe -m profit_engine.call_gateway
```

The worker checks synthesis and prepares the greeting before accepting calls. `CALL_SINHALA_TTS_URL` defaults to `http://127.0.0.1:8716/tts`. `CALL_MEDIA_PORT` defaults to `9019`. The voice endpoint creates WAV audio in memory. Put optional native-speaker recordings in `CALL_PROMPTS_DIR` (defaults to `.runtime/call-prompts`). Use these names for the recordings you supply: `welcome.wav`, `greeting.wav`, `help.wav`, `repeat.wav`, `handoff.wav`, `thanks.wav`, and `goodbye.wav`. Missing recordings are synthesized by the neural voice.

## Connect Asterisk

Install Asterisk on a compatible host and enable AudioSocket, `func_curl`, `TryExec`, `MD5`, and `RAND`. Include [aswanna.conf](aswanna.conf) in `extensions.conf` and configure the `aswanna-officer` PJSIP endpoint. Install an `aswanna-unavailable` Sinhala recording in Asterisk's sounds directory for connection failures. By default the dialplan uses `http://127.0.0.1:3001/api/call-availability/route` and `127.0.0.1:9019`. Set `CALL_ROUTING_URL` and `CALL_MEDIA_ADDRESS` in Asterisk's environment if your services use different ports or are on an access-controlled private connection. The example handles a single concurrent agent call.

Route a test extension to `s@aswanna-advisory` and verify officer available, paused, and no-answer cases. The phone service processes speech in memory and keeps the source-backed answer only when the caller opts into a follow-up.

## Connect a public inbound number

Use a carrier or an office PBX that delivers your public number (DID) to Asterisk over an IP-authenticated SIP trunk. Obtain the exact inbound Request-URI number, the provider's SIP source addresses, and the transport settings. Configure the carrier transport and restrict SIP/RTP to the approved network in the PBX firewall. If the carrier requires registration, terminate that registration at the carrier-facing PBX or SBC and use its trusted peer address for this inbound leg. [Asterisk PJSIP trunk examples](https://docs.asterisk.org/Configuration/Channel-Drivers/SIP/Configuring-res_pjsip/res_pjsip-Configuration-Examples/)

With the carrier values supplied in environment variables, generate the PJSIP and dialplan includes for that exact number:

```powershell
python telephony/configure_inbound.py --did $env:ASWANNA_PUBLIC_DID --peer $env:ASWANNA_CARRIER_PEER --transport $env:ASWANNA_CARRIER_TRANSPORT --output .runtime/aswanna-call/pbx
```

Include `aswanna-carrier.pjsip.conf` in `pjsip.conf` and `aswanna-carrier.extensions.conf` in `extensions.conf`, alongside `aswanna.conf`. Use `--peer` once for each verified carrier source address. Confirm the expected DID with the carrier, then reload the PJSIP endpoints and dialplan. The DID goes through the same officer routing as `7000`. When the carrier confirms it supplies network-verified caller ID, regenerate with `--trusted-caller-id` to enable the follow-up path for presented numbers. CONFIRM WITH DoA which line and officer can be used in the deployment.

## Configure WhatsApp summaries

On the automated branch, the Sinhala prompt asks the caller to press **1** after the prompt to receive a WhatsApp summary at the number they called from. Pressing **2** or waiting continues directly to the agent. The gateway prepares a message after hang-up only when the caller opted in and received a source-backed seed or cultivation-cost answer. Officer-answered calls and hidden caller IDs produce no WhatsApp message. [WhatsApp Business Messaging Policy](https://business.whatsapp.com/policy)

Set `CALL_WHATSAPP_MODE=preview` on the main Aswanna API and the AudioSocket worker for a local trial. Set the same random `CALL_FOLLOWUP_TOKEN` on Asterisk, the API, and the worker, using at least 32 URL-safe characters. Set Asterisk's `CALL_FOLLOWUP_URL` to the private main API address ending in `/api/call-followup/caller`. Install the [Sinhala consent prompt](prompts/aswanna-whatsapp-consent.wav) on the PBX host and set `CALL_FOLLOWUP_KEYPAD_PROMPT` to its absolute path without `.wav`. Use RFC 4733 or the keypad signaling negotiated with the carrier. The metadata request binds the trusted caller number and keypad decision to the AudioSocket call. Extension `7000` stays separate from this carrier context. The API and worker share `.runtime/aswanna-call/followups.sqlite3` by default. If you set `CALL_WHATSAPP_DB`, use the same private database path for both processes.

In preview mode, consented messages appear under `preview` in the local outbox totals. Preview entries stay separate from the live send queue. If the keypad prompt setting is empty, preview offers spoken consent after an answer. The command reports totals without printing caller numbers or message text.

```powershell
python -m profit_engine.call_followup
```

For live delivery, configure the keypad prompt and use a WhatsApp Business Platform sender with a Meta-approved template for the requested follow-up. The template takes one positional text parameter in its body, filled with the Sinhala answer. Use the exact template name and language code shown by WhatsApp Manager. Set these on the API and worker, then switch `CALL_WHATSAPP_MODE` to `live` on both:

| Environment variable | Value |
| --- | --- |
| `WHATSAPP_GRAPH_VERSION` | A supported Graph API version for the app |
| `WHATSAPP_PHONE_NUMBER_ID` | The business sender's phone number ID |
| `WHATSAPP_ACCESS_TOKEN` | The server-side token with messaging permission |
| `WHATSAPP_TEMPLATE_NAME` | The approved follow-up template name |
| `WHATSAPP_TEMPLATE_LANGUAGE` | The exact approved template language code |
| `WHATSAPP_APP_SECRET` | The Meta app secret used to validate status notifications |
| `WHATSAPP_WEBHOOK_VERIFY_TOKEN` | A private token you choose for the webhook verification challenge |

Publish only `/api/call-followup/whatsapp-webhook` through an HTTPS reverse proxy for Meta's `messages` webhook. Exclude challenge query strings from access logs. The gateway sends the approved template to the consented caller after hang-up. An accepted send is recorded separately from delivered, read, or failed status. A phone number alone gives no proof of a WhatsApp account. A failed delivery clears the queued message, and an ambiguous send is held for its delivery status without an automatic duplicate. [Meta Cloud API](https://developers.facebook.com/documentation/business-messaging/whatsapp/overview/) · [Meta webhook documentation](https://developers.facebook.com/docs/graph-api/webhooks/getting-started/)

The outbox removes the phone number and answer after submission, failure, or expiry. Pending or preview text expires within one day, and delivery receipts expire within seven days.

## Dial extension 7000 on Windows

Start Docker Desktop and build the `aswanna-local-pbx` image using the command below. Keep the browser preview and the AudioSocket gateway running, then run this from the repository root:

```powershell
.\telephony\start-local-sip.ps1
```

Add a SIP account in a Windows softphone such as [MicroSIP Lite](https://www.microsip.org/downloads).

| Account setting | Value |
| --- | --- |
| SIP server | `127.0.0.1:5070` |
| Domain | `127.0.0.1:5070` |
| Username and login | `farmer-test` |
| Password | The `farmer-test` value in `.runtime/local-sip/accounts.json` |
| Transport | UDP |

Leave **SIP proxy** blank and include `:5070` in both fields so MicroSIP registers and dials on the same port. After the account registers, dial `7000` from the `farmer-test` account. You can also dial the full SIP address `7000@127.0.0.1:5070`. The agent answers automatically.

Wait for the greeting to finish, then ask `බීජ කොපමණ ඕනෙද?`. Give details such as the crop (`දෙමුහුන් බඩ ඉරිඟු`), the zone (`වියළි කලාපය`), or the acreage (`අක්කර දෙකක්`) when asked. Say `ඔව්` if the agent repeats your acreage correctly. Wait for the agent to finish speaking before each reply. The SIP and audio ports are published on Windows loopback, so use the softphone on the same computer. Calls from the mobile network need an inbound phone line.

When asked for acres, you can answer with just `දෙකක්`. Say the unit explicitly for hectares. If the agent proposes a crop you did not say, reply `නෑ` and give the crop name again.

By default the local test reaches the agent directly. For an existing Aswanna backend, set `CALL_ROUTING_URL` to its private `/api/call-availability/route` endpoint and set `CALL_ROUTING_TOKEN` to the matching value before starting the container. Run `docker stop aswanna-private-sip` to stop the local line or before changing its settings.

### Try availability and the timed pause on the same computer

Keep Docker Desktop, the Sinhala preview, and the AudioSocket gateway running. From the repository root, start the officer lab using the installed Aswanna dependencies and the MongoDB binary from the Aswanna tests:

```powershell
node .\Aswanna\scripts\run-officer-lab.mjs
```

After the lab reports that it is ready, run this in a second PowerShell window from the repository root:

```powershell
.\telephony\start-local-sip.ps1 -OfficerLab
```

Open [Call availability](http://127.0.0.1:8731/call-availability) and sign in with the `email` and `password` in `.runtime/officer-lab/credentials.json`. This lab uses a separate local database and generated officer account. Set hours that include the current Sri Lanka time.

Register a second softphone instance with `aswanna-officer` as its username and login. Use the `aswanna-officer` password in `.runtime/local-sip/accounts.json` and the same server, domain, and transport as the caller. MicroSIP's portable edition supports separate instances when each uses its own folder. [MicroSIP instructions](https://www.microsip.org/faq)

1. Dial `7000` from `farmer-test`. The officer softphone rings during saved working hours.
2. Select the 30-minute pause in **Call availability**, then dial again. The Sinhala agent answers without ringing the officer.
3. Clear the pause and dial again. Let the officer ring for 15 seconds to hear the agent take over.

## Repeat the SIP routing test

On a machine with Docker Desktop, from the repository root:

```powershell
docker build -t aswanna-local-pbx -f telephony/Dockerfile.pbx telephony
$pbxMount = 'type=bind,src=' + (Resolve-Path telephony).Path + ',dst=/test,readonly'
docker run --rm --network none --mount $pbxMount --entrypoint python3 aswanna-local-pbx /test/pbx_smoke.py
```

The disposable container places SIP calls to extension `7000` using the shipped dialplan. Its simulated officer and routing endpoint exercise an answered call, an active pause, and a `CANCEL` after the officer's ring timeout. The tests publish no ports and require no phone number.

To test the inbound carrier branch in the same isolated container, add `--env CALL_SMOKE_CARRIER=1` before the image name. The test accepts a synthetic carrier DID, rejects the wrong number, and sends real SIP keypad events to confirm that consent binds to the matching AudioSocket call and a decline skips the metadata write.

To also verify real SinhalaVITS speech on Windows, keep the browser preview running. In another PowerShell window start the gateway:

```powershell
$env:CALL_SINHALA_TTS_URL = 'http://127.0.0.1:8717/tts'
.\.venv-voice\Scripts\python.exe -m profit_engine.call_gateway
```

Wait for `Sinhala AudioSocket gateway ready`, then run this using the same `$pbxMount` variable as above:

```powershell
docker run --rm --mount $pbxMount --env CALL_SMOKE_REAL_MEDIA_HOST=host.docker.internal --entrypoint python3 aswanna-local-pbx /test/pbx_smoke.py
```

This second command runs a separate SIP call that forwards the greeting from the real local voice gateway to Asterisk and checks for voiced PCM. A carrier connection and farmer listening tests are separate checks.

## Verification

```powershell
.venv-voice/Scripts/python.exe -m pytest -q profit_engine/test_call_gateway.py profit_engine/test_call_followup.py
npm --prefix Aswanna test
npm --prefix Aswanna run check:sinhala
```

The tests exercise the AudioSocket protocol over a local TCP connection using fixtures for speech inference. For field verification, record end-to-end latency and whether farmers can repeat the correct amount, unit, and next action over the actual phone channel. Confirm crop guidance with the officer before involving farmers.
