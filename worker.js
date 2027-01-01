export default {
  async fetch(req, env) {
    if (req.headers.get("X-Telegram-Bot-Api-Secret-Token") !== env.WEBHOOK_SECRET) return new Response("no", { status: 403 });
    let chat, tg;
    try {
    const u = await req.json();
    const q = u.callback_query;
    const msg = q ? q.message : u.message;
    chat = String(msg?.chat?.id);
    if (!env.CHAT_ID.split(",").map(s => s.trim()).includes(chat)) return new Response("ok");
    tg = (m, body) => fetch(`https://api.telegram.org/bot${env.TELEGRAM_TOKEN}/${m}`,
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    let data = q?.data;
    if (!q && /^(yes|y|cv)\b/i.test(msg.text || "")) data = msg.reply_to_message?.reply_markup?.inline_keyboard?.[0]?.[0]?.callback_data;
    if (q) await tg("answerCallbackQuery", { callback_query_id: q.id });
    if (!data?.startsWith("cv:")) {
      await tg("sendMessage", { chat_id: chat, text: "Tap Make CV, or reply yes to a job message." });
      return new Response("ok");
    }
    const r = await fetch(`https://api.github.com/repos/${env.REPO}/actions/workflows/cv.yml/dispatches`, {
      method: "POST",
      headers: { Authorization: `Bearer ${env.GITHUB_TOKEN}`, "User-Agent": "job-bot", Accept: "application/vnd.github+json" },
      body: JSON.stringify({ ref: "main", inputs: { job_id: data.slice(3), chat_id: chat } }),
    });
    await tg("sendMessage", { chat_id: chat, text: r.ok ? "Making your CV…" : `Couldn't start (GitHub ${r.status}).` });
    return new Response("ok");
    } catch (e) {
      console.log("Worker error:", e);
      // answer ok so Telegram does not keep resending the same tap
      if (tg) await tg("sendMessage", { chat_id: chat, text: "Something went wrong. Please try again." }).catch(() => {});
      return new Response("ok");
    }
  },
};
