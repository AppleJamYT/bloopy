# Job bot setup

1. **Telegram:** message @BotFather, send /newbot, copy the token. Open your bot and press Start.
   Visit https://api.telegram.org/bot<TOKEN>/getUpdates and copy chat > id.
2. **Gemini:** create a free API key in Google AI Studio.
3. **GitHub:** create a PRIVATE repo and upload everything here, including the .github folder.
   Under Settings > Secrets and variables > Actions add:
   GEMINI_API_KEY, TELEGRAM_TOKEN, TELEGRAM_CHAT_ID, CONTACTS (your email, phone, portfolio on one line).
4. **First run:** Actions > backfill > Run workflow (once; again if the report says jobs are left).
   After that the daily search runs by itself.
5. **Make CV button:** create a Cloudflare Worker, paste worker.js, deploy. Add these variables (as secrets):
   TELEGRAM_TOKEN, CHAT_ID, REPO (yourname/reponame), WEBHOOK_SECRET (any long word of letters and numbers),
   GITHUB_TOKEN (fine-grained token, this repo only, Actions: read and write).
6. Visit once:
   https://api.telegram.org/bot<TOKEN>/setWebhook?url=<WORKER_URL>&secret_token=<WEBHOOK_SECRET>

A friend can receive jobs too: they press Start on the bot, then add their chat id after a comma in both
TELEGRAM_CHAT_ID and CHAT_ID. They can then also request your CV, which includes your contacts.

Optional backup when Gemini runs out: add a `DEEPSEEK_API_KEY` secret (paid, prepaid balance). It receives the CV text.

Never commit keys. Free Gemini tiers may use what you send to improve Google's products.

## Preferences
Cities, favourite brands and search phrases are in `prefs.py`.

## Instagram checks (optional)
Reads captions of the favourite brands' posts through Meta's Business Discovery API. Stories are not included,
and only business or creator accounts can be read.
1. Switch your Instagram to a professional account and link it to a Facebook Page you manage.
2. At developers.facebook.com create an app, and in Graph API Explorer create a token with
   instagram_basic, instagram_manage_insights and pages_read_engagement. Extend it to a long-lived token
   (it expires after about 60 days, so renew it then).
3. Find your Instagram user ID with `me/accounts?fields=instagram_business_account`.
4. Add the GitHub secrets IG_TOKEN and IG_USER_ID.
