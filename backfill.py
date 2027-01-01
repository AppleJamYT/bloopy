"""Run once: listings from the past 45 days that still look open. Safe to run again to continue."""
import csv, io, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from daily import *
from prefs import MAX_AGE_DAYS, SECTIONS, TYPE_NAMES, group_label, kind, pay_note, recent, same_job, section

LIMIT = 300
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

def backfill():
    cv = open("cv.txt", encoding="utf-8").read()
    jobs = load()
    found, report = search(hours=24 * MAX_AGE_DAYS, wanted=50)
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
    # matches saved by earlier runs that have no employer type yet are checked again
    old = [(k, v) for k, v in jobs.items() if "title" in v and "fits" not in v and recent(v) and not blocked(v["title"], v.get("company", ""))]
    good, failed = review_all(old + [x for x in batch if x[1]["status"] != "closed"], cv, jobs)
    for key, job in good:
        jobs[key] = job
    save(jobs)
    # every match inside the cutoff, old and new, best first, each job once
    matches = []
    for key, job in sorted(((k, v) for k, v in jobs.items() if "title" in v and recent(v)
                            and not blocked(v["title"], v.get("company", ""), v.get("description", ""))), key=lambda x: order(x[1])):
        marked = [jobs[k] for k in handled() if "title" in jobs.get(k, {})]
        if key not in handled() and not any(same_job(job, other) for other in marked + [m for _, m in matches]):
            matches.append((key, job))
    sent = sum(send_job(key, job) for key, job in matches)
    if matches:
        out = io.StringIO()
        cols = ["section", "new", "preference_group", "rating", "title", "company", "type", "location", "pay",
                "pay_note", "posted", "status", "fits", "gap", "url", "comment"]
        w = csv.DictWriter(out, cols, extrasaction="ignore")
        w.writeheader()
        for _, job in matches:
            row = dict(job, section=SECTIONS[section(job)], new="" if job.get("in_csv") else "New",
                       preference_group=group_label(job), type=TYPE_NAMES.get(kind(job), "Other"),
                       pay_note=pay_note(job))
            # stop spreadsheet apps reading listing text as a formula
            w.writerow({k: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v
                        for k, v in row.items()})
        delivered = False
        for chat in chats():
            try:
                send_file(chat, "open_jobs.csv", out.getvalue().encode("utf-8-sig"), "All matches")
                delivered = True
            except Exception as e:
                print("CSV failed:", e)
        if delivered:
            for _, job in matches:
                job["in_csv"] = True
            save(jobs)
    extra = send_posts(jobs, 31, discover=True)
    left = len(waiting) - len(batch) + failed
    notify(f"45-day report: {len(found)} found, {closed} closed, {len(matches)} matches, {sent} sent, "
           f"{failed} reviews failed. About {left} still to check" + (" (run again to continue)." if left else ".")
           + f"\n{extra}\n" + "\n".join(report))

if __name__ == "__main__":
    run(backfill)
