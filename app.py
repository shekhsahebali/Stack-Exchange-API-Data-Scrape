import requests
import csv
import time
import html2text
import os

# ---------------- CONFIG ----------------

SITE = input('Site (default stackoverflow): ')
SITE = str(SITE) if SITE.strip() else 'stackoverflow'
START_PAGE = input('Start from PAGE (default 1): ')
START_PAGE = int(START_PAGE) if START_PAGE.strip() else 1
MAX_PAGES = input('MAX_PAGES (default 50): ')
MAX_PAGES = int(MAX_PAGES) if MAX_PAGES.strip() else 50
OUTPUT_FILE = f"{SITE}_data.csv"
SLEEP_TIME = 1
PAGE_SIZE = 100
API_KEY = os.getenv("STACKEXCHANGE_API_KEY") # https://stackapps.com/applications

# ---------------- INIT ----------------


html_to_md = html2text.HTML2Text()
html_to_md.ignore_links = True

fieldnames = [
    "question_id",
    "title",
    "body",
    "answers",
    "accepted_answer"
]

file_exists = os.path.exists(OUTPUT_FILE)
print('OUTPUT_FILE NAME:- ', OUTPUT_FILE)

with open(OUTPUT_FILE, "a", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)

    if not file_exists:
        writer.writeheader()

    for page in range(START_PAGE, MAX_PAGES + 1):
        print(f"Fetching questions page {page}...")

        resp_q = requests.get(
            "https://api.stackexchange.com/2.3/questions",
            params={
                "order": "desc",
                "sort": "votes",
                "site": SITE,
                "pagesize": PAGE_SIZE,
                "page": page,
                "filter": "withbody",
                "key": API_KEY
            }
        )

        items = resp_q.json().get("items", [])
        if not items:
            break

        question_ids = [str(q["question_id"]) for q in items]
        answers_by_qid = {}
        accepted_answer_by_qid = {}

        for i in range(0, len(question_ids), 100):
            batch_ids = ";".join(question_ids[i:i+100])

            resp_a = requests.get(
                f"https://api.stackexchange.com/2.3/questions/{batch_ids}/answers",
                params={
                    "order": "desc",
                    "sort": "votes",
                    "site": SITE,
                    "filter": "withbody",
                    "key": API_KEY
                }
            )

            for ans in resp_a.json().get("items", []):
                qid = ans["question_id"]
                answers_by_qid.setdefault(qid, []).append(ans["body"])

                if ans.get("is_accepted", False):
                    accepted_answer_by_qid[qid] = ans["body"]

            time.sleep(SLEEP_TIME)

        for q in items:
            qid = q["question_id"]

            if qid not in answers_by_qid:
                continue

            writer.writerow({
                "question_id": qid,
                "title": html_to_md.handle(q["title"]),
                "body": html_to_md.handle(q["body"]),
                "answers": " ||| ".join(
                    html_to_md.handle(a) for a in answers_by_qid[qid]
                ),
                "accepted_answer": html_to_md.handle(
                    accepted_answer_by_qid[qid]
                ) if qid in accepted_answer_by_qid else ""
            })

        answers_by_qid.clear()
        accepted_answer_by_qid.clear()
        time.sleep(SLEEP_TIME)

print("CSV append run completed.")
