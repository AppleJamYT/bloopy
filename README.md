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

Never commit keys. Free Gemini tiers may use what you send to improve Google's products.
