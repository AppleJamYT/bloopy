"""Run once: listings from the past 6 months that still look open. Safe to run again to continue."""
import csv, io, urllib.request, urllib.error, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from daily import *
from make_cv import send_file

LIMIT, SEND = 150, 25
CLOSED = ("no longer accepting applications", "this job has expired", "job is no longer available")

def status(job):
    try:
        req = urllib.request.Request(job["url"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            page = r.read().decode(errors="ignore").lower()
        if any(c in page for c in CLOSED):
            return "closed"
        return "open" if job["title"].lower() in page else "unverified"
    except urllib.error.HTTPError as e:
        return "closed" if e.code in (404, 410) else "unverified"
    except Exception:
        return "unverified"

def links():
    q = urllib.parse.quote("contour apparel designer hiring India")
    return ("Check these by hand:\n"
            f"Facebook: https://www.facebook.com/search/posts?q={q}\n"
            "Instagram: https://www.instagram.com/explore/tags/fashiondesignerjobs/\n"
            f"LinkedIn posts: https://www.linkedin.com/search/results/content/?keywords={q}\n"
            "Foundit: https://www.foundit.in\nShine: https://www.shine.com\nApna: https://apna.co")

def backfill():
    cv = open("cv.txt", encoding="utf-8").read()
    jobs = load()
    found, report = search(hours=24 * 180, wanted=50)
    waiting = fresh(found, jobs)
    batch = waiting[:LIMIT]
    with ThreadPoolExecutor(4) as pool:
        states = list(pool.map(status, [j for _, j in batch]))
    closed = 0
    for (key, job), state in zip(batch, states):
        job["status"] = state
        if state == "closed":
            jobs[key] = {"seen": str(datetime.date.today())}
            closed += 1
    save(jobs)
    good, failed = review_all([x for x in batch if x[1]["status"] != "closed"], cv, jobs)
    for key, job, r in good:
        jobs[key] = job
    save(jobs)
    for key, job, r in good[:SEND]:
        if job["status"] == "unverified":
            r["comment"] = "(Could not confirm it is still open.) " + str(r.get("comment", ""))
        send_job(key, job, r)
    if good:
        out = io.StringIO()
        cols = ["rating", "title", "company", "location", "pay", "posted", "status", "url"]
        w = csv.DictWriter(out, cols + ["comment"], extrasaction="ignore")
        w.writeheader()
        for _, job, r in good:
            row = {**job, "comment": r.get("comment", "")}
            # stop spreadsheet apps reading listing text as a formula
            w.writerow({k: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v
                        for k, v in row.items()})
        for chat in chats():
            try:
                send_file(chat, "open_jobs.csv", out.getvalue().encode("utf-8-sig"), "All matches")
            except Exception as e:
                print("CSV failed:", e)
    left = len(waiting) - len(batch) + failed
    notify(f"6-month report: {len(found)} found, {closed} closed, {len(good)} matches, {failed} reviews failed. "
           f"About {left} still to check" + (" (run again to continue)." if left else ".") + "\n" + "\n".join(report))
    notify(links())

if __name__ == "__main__":
    run(backfill)
