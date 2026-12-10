<p align="center">
  <img src="assets/logo.svg" alt="Claude Desktop Go Bridge — OpenCode Go models inside Claude Desktop" width="640">
</p>

# Claude Desktop Go Bridge

> **Claude Desktop — without Claude's subscription, and without its model list.**
> Your full OpenCode Go lineup, chatting inside the app you already like.
> One tiny proxy on your own PC. Your key never leaves it.

Use your OpenCode Go subscription inside the Claude Desktop app.
No Claude subscription needed. No installs needed (Python only).

**How it works:** Claude Desktop only accepts model IDs that look like
Anthropic models. This tiny local proxy shows it safe IDs
(`anthropic/go-1`, `go-2`, `go-3`) and forwards each chat to your real
Go model. Your key never leaves your own PC.

> Each person uses their OWN key. Never share keys. One key = one
> person. Sharing one key drains that person's limits and can get the
> workspace flagged.

## About

Claude Desktop's third-party (gateway) mode only accepts model IDs that
look like Anthropic models, so OpenCode model names get rejected in its
setup screen. This bridge runs on your own PC and shows Desktop safe
alias IDs, then forwards each chat to your real OpenCode model with
your key. No cloud service, no account, no data leaves your machine
except your chat requests going to OpenCode — same as using OpenCode
itself.

Made for people with an OpenCode subscription (Go recommended,
pay-as-you-go also works) who prefer Claude Desktop as their chat app.
Bring your own key; nothing here gives or needs anyone else's access.

## You need

1. Windows PC with Python (check: open terminal, type `python --version`).
2. Claude Desktop app installed.
3. An OpenCode API key (`oc_sk_...` from opencode.ai/console > Account >
   Personal API keys). Go subscription recommended; Console pay-as-you-go
   also works (change `upstream` in `aliases.json`). Each person uses
   their OWN key — never share keys.

## Setup (10 minutes)

**Step 1 — Get the files.**
Click `Code` > `Download ZIP` on this repo page, extract it anywhere,
e.g. `Documents\claude-go-bridge`.

**Step 2 — Add your key.**
Open the folder. Open Notepad, paste ONLY your `oc_sk_...` key, save as
`go_key.txt` inside the folder (same place as `proxy.py`).
Never send this file to anyone.

**Step 3 — Start the bridge.**
Double-click `start-claude-go-proxy.bat`. A black window opens and stays
open while you chat. It prints:
`claude-go-proxy on http://127.0.0.1:8040`. Keep it open. Minimize it,
don't close it.

**Step 4 — Open Developer Mode in Claude Desktop.**
Sign out to the sign-in screen. Click the menu top-left,
`Help` > `Troubleshooting` > `Enable Developer Mode`. The app relaunches.
Then `Developer` > `Configure Third-Party Inference`.

**Step 5 — Fill in Connection.**
- Inference provider: `Gateway`
- Gateway base URL: `http://127.0.0.1:8040`
- Credential kind: `Static API key`
- Gateway API key: type anything (e.g. `local`). The real key stays in
  your `go_key.txt`; the proxy uses that.
- Gateway auth scheme: `Bearer`
- If Proxy server URL / PAC URL fields have `example.com` text in them,
  clear them to blank. Same for the Model catalog URL field.
- Stream idle timeout: leave `300`. Server-side Auto mode checks: OFF.

**Step 6 — Add your models.**
In the MODELS section click `+ Add model` for each model you want
(three is a good number). The Model ID must be the alias ID from your
`aliases.json`, NOT the real Go model name. Example for the default
`aliases.json` in this repo:

| Model ID | Display name | Tier alias | Claude model behind this ID |
|---|---|---|---|
| `anthropic/go-1` | DeepSeek V4.1 Flash | `haiku` | `claude-haiku-5-5` |
| `anthropic/go-2` | MiniMax M3.1 Flash | `sonnet` | `claude-sonnet-5-5` |
| `anthropic/go-3` | Muse Spark 1.3 Contributor | `sonnet` | `claude-sonnet-5-5` |

Rules for your own picks:
- Fast/cheap models (Flash, small) → Tier alias `haiku`, behind
  `claude-haiku-5-5`.
- Strong/reasoning models → Tier alias `sonnet`, behind
  `claude-sonnet-5-5`.
- Offer 1M-context variant: OFF for all (Go models already run at 1M
  natively; that toggle only adds Claude's separate 1M SKU).
- Max effort: leave blank.
- Best compatibility: models whose native API is `messages`
  (Claude models, MiniMax-M3, Qwen, MiniMax-M4) need no translation.
  `chat-completions` models (DeepSeek, Kimi, GLM, MiniMax Flash, Hy,
  MiMo, LongCat, Step) translate well. `responses`-only models
  (Spark Contributors, GPT Lunas, Grok) and decision/embedding models
  may fail — test them last.
- See all your available models at
  `https://opencode.ai/inference/go/v1/models` or on your Go page.
  Copy the exact model ID into `aliases.json`, keep the alias ID in
  `anthropic/go-N` form (no brand names — desktop blocklists grow).

**Step 7 — Apply and chat.**
Click `Test connection` (should pass), then `Apply Changes`, `Relaunch`.
Start a NEW chat, pick a model from the picker, say hi.
Old chats from before this setup will show "model isn't available" —
that is normal, always test in a new chat.

## Change models later

1. Edit `aliases.json` in Notepad (keep IDs in `anthropic/go-N` form,
   no brand names in the ID — desktop blocklists grow).
2. Close the black window, double-click the `.bat` again.
3. Update the matching Model ID rows in Claude Desktop, Apply, new chat.

## Make it start with Windows (optional)

Right-click `start-claude-go-proxy.bat` > Create shortcut. Press
`Win+R`, type `shell:startup`, Enter. Move the shortcut into that folder.

## Troubleshooting

- `Invalid: Model list`, Save blocked: a Model ID doesn't look like an
  Anthropic model. IDs must contain `anthropic`/`claude`/`sonnet`/`opus`/
  `haiku` and no brand names. Use the `anthropic/go-N` form.
- `This deployment doesn't support this model`: you are in an old chat
  made before Apply. Open a NEW chat and pick the model again.
- Upstream HTTP 403 in the black window: your key works but Go refused
  that model. Open opencode.ai/console > Settings > Privacy (DeepSeek
  needs Regions Global; Spark/Beam need the train-on-data consent).
- Nothing connects at all: the black window is closed. Reopen it.
- `MissingSessionID`: you pointed Claude Desktop at OpenCode directly
  instead of `http://127.0.0.1:8040`. Use the bridge URL.

## Notes

- Desktop only. The Claude phone apps have no gateway/developer mode,
  so these chats stay on this PC. Move to a new PC via
  Settings > Import & export > Export/Import.
- Bringing old claude.ai chats: Settings > Import & export > Import…
  If it says import isn't enabled for your deployment, enable it first:
  in the third-party config window use Export to save your JSON, add
  `"claudeAiImport": {"enabled": true, "exportEnabled": true}`,
  load it back via Import configuration, Apply Changes, relaunch.
  Then choose your claude.ai export zip (download it fresh — the email
  link expires in 24 hours). One-time copy, attachments must be re-added.
