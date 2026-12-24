#!/usr/bin/env python3
"""Write a made-up LinkedIn data export to example/sample-export/ so the import can be tried without real data.

Everyone in it is invented: the sender (Sam Rivera), the people messaged, and their companies. Profile links use
example.com so none of them can point at a real person. The CSV headers and date formats copy the real export.
"""
import csv, sys
from pathlib import Path

if any(x in ("-h", "--help") for x in sys.argv[1:]):
    print((__doc__ or "").strip())
    sys.exit(0)

OUT = Path(__file__).resolve().parent / "sample-export"
ME = "Sam Rivera"
ME_URL = "https://example.com/in/sam-rivera-demo"

# (person, first message(s) from Sam, reply from them or None, optional Sam follow-up before reply)
# Each tuple: name, channel, date, [Sam messages before any reply], their reply or None, [Sam after reply]
CONVS = [
    ("Jordan Okafor", "dm", "2026-03-02 16:10:00", [
        "Hi Jordan, I'm moving into RevOps after six years running a warehouse team. What's one report you wish every new analyst knew how to build?"],
     "Pipeline coverage by stage, honestly. Most people only look at the total.", [
        "That's helpful, thanks. I'll build one this week from the demo CRM I use and send it over if you're up for a look."]),
    ("Priya Venkataraman", "dm", "2026-03-03 17:22:00", [
        "Hi Priya, I'm moving into RevOps and I've been cleaning up lead routing in a demo CRM. How did you decide when round robin stopped working for your team?"],
     "When territories showed up. Happy to share how we split it.", []),
    ("Marcus Bell", "dm", "2026-03-04 15:05:00", [
        "Hey Marcus, saw your post on stage definitions. I'm moving into RevOps. Which stage exit rule caused the most arguments on your team?"],
     "Ha, 'qualified'. Always qualified.", ["Ha, figures. Do you write the exit rule down in the CRM or keep it in a doc?"]),
    ("Elena Duarte", "dm", "2026-03-05 18:40:00", [
        "Hi Elena, I'm getting into RevOps and building small reporting projects to learn. What's the first dashboard you'd want a new hire to rebuild?"],
     "Show the messy data you started from, not just the dashboard.", []),
    ("Tomasz Wierzbicki", "dm", "2026-03-06 14:15:00", [
        "Hi Tomasz, I'm moving into RevOps. What's the first thing you check when a forecast looks off?"],
     None, []),
    ("Hannah Liu", "dm", "2026-03-09 16:30:00", [
        "Hi Hannah, I'm moving into RevOps and teaching myself SQL on pipeline data. Do you remember which query you ran most in your first month?"],
     "Win rate by source. Every single week.", []),
    ("Diego Marín", "dm", "2026-03-10 19:02:00", [
        "Hello Diego, I hope you are doing well. I wanted to reach out because I am passionate about revenue operations and I am looking for new opportunities. I have experience in operations, reporting, team leadership, process improvement and customer service. I would love to connect and learn more about your team and any openings you may have. Please let me know if you have time for a 30 minute call this week or next. Thank you for your time and consideration."],
     None, ["Hi Diego, just following up on my last message. Let me know if you have time to chat!"]),
    ("Grace Adeyemi", "dm", "2026-03-11 15:45:00", [
        "Hello Grace, I hope this message finds you well. I am reaching out to introduce myself. I recently began my journey into revenue operations and I am eager to leverage my skills in a dynamic, fast paced environment. Would you be open to a 20 minute call to discuss potential opportunities?"],
     None, []),
    ("Felix Hartmann", "dm", "2026-03-12 17:10:00", [
        "Hi Felix, I'm interested in RevOps roles and I've been building practice dashboards. Can we set up a 15 minute call to talk about your team?"],
     None, ["Hi Felix, circling back on this. Any time next week?"]),
    ("Nadia Rahman", "dm", "2026-03-13 16:55:00", [
        "Hi Nadia, I'm moving into RevOps. When you inherit a messy CRM, what do you fix first?"],
     "Duplicates, then owner fields. Nothing else matters until those are clean.", []),
    ("Owen Fitzgerald", "dm", "2026-03-16 18:20:00", [
        "Hello Owen, I am very passionate about data and I'm excited to explore opportunities in revenue operations. I have strong skills in Excel, reporting, communication and stakeholder management. Do you have time for a call?"],
     None, []),
    ("Leila Haddad", "inmail", "2026-03-17 15:00:00", [
        "Hi Leila, I saw the RevOps analyst opening on your team. I've been building pipeline reports in a demo CRM to learn the work. Could I ask one question about what the first 90 days look like?"],
     "Sure, ask away.", ["Thanks! What's the one thing a new analyst usually gets wrong in month one?"]),
    ("Kenji Watanabe", "dm", "2026-03-18 16:12:00", [
        "Hi Kenji, I'm moving into RevOps. What's one metric your sales leaders ask for that's harder to build than it sounds?"],
     None, []),
    ("Ruth Mensah", "dm", "2026-03-19 17:33:00", [
        "Hi Ruth, I'm moving into RevOps and I've been practicing lead scoring on a sample dataset. How many fields did your first scoring model use?"],
     "Five. We cut it to three a month later.", []),
    ("Arjun Mehta", "dm", "2026-03-20 15:28:00", [
        "Hey Arjun, saw you moved from support ops into RevOps. What made that switch easier than you expected?"],
     "Knowing the tickets made the customer data make sense. Use that.", []),
]

INVITES = [
    ("Chloe Martin", "2026-03-02", "Hi Chloe, noticed you're hiring a revenue operations analyst. Is there a good time this week for a short call about the team?", True),
    ("Samuel Osei", "2026-03-03", "Hey Samuel, I'm applying for the sales ops opening on your team. Open to a short call this week?", True),
    ("Isabel Moreno", "2026-03-04", "Hi Isabel, the RevOps analyst posting fits what I've been building toward. Free for a short call Thursday?", True),
    ("Victor Lindqvist", "2026-03-05", "Hello Victor, I hope you're doing well. I came across your profile and was impressed by your background. I'd love to connect and learn more about your journey in revenue operations.", False),
    ("Amara Nwosu", "2026-03-06", "Hi Amara, I'd love to connect with you as I explore opportunities in revenue operations and GTM.", False),
    ("Lucas Ferreira", "2026-03-09", "Hi Lucas, saw your post on cleaning up stage definitions. Moving into RevOps myself and would like to follow your work.", True),
    ("Mei Chen", "2026-03-10", "Hey Mei, saw the GTM operations opening on your team. Could we talk for ten minutes on Wednesday?", True),
    ("Rafael Costa", "2026-03-11", "Hello Rafael, I'm passionate about revenue operations and looking to expand my network with like minded professionals. Looking forward to connecting!", False),
    ("Zoe Papadopoulos", "2026-03-12", "Hi Zoe, I'm interested in the revenue analyst opening. Got time for a short call this week?", True),
    ("Daniel Kowalski", "2026-03-13", "Hi Daniel, I came across your profile and would love to connect to learn about opportunities at your company.", False),
]
REPLIED_AFTER_INVITE = {"Chloe Martin": "Sure, Thursday works. What time?",
                        "Mei Chen": "Happy to. Send a time."}


def url(name):
    return "https://example.com/in/" + name.lower().replace(" ", "-").replace("í", "i") + "-demo"


def us_date(iso):
    y, m, d = iso.split("-")
    return f"{int(m)}/{int(d)}/{y[2:]}, 10:15 AM"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "Profile.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["First Name", "Last Name", "Maiden Name", "Address", "Birth Date", "Headline", "Summary",
                    "Industry", "Zip Code", "Geo Location", "Twitter Handles", "Websites", "Instant Messengers"])
        w.writerow(["Sam", "Rivera", "", "", "", "Operations lead moving into RevOps (demo persona)", "", "", "",
                    "", "", "", ""])

    rows = []
    hdr = ["CONVERSATION ID", "CONVERSATION TITLE", "FROM", "SENDER PROFILE URL", "TO", "RECIPIENT PROFILE URLS",
           "DATE", "SUBJECT", "CONTENT", "FOLDER", "IS MESSAGE DRAFT"]
    for i, (name, ch, date, before, reply, after) in enumerate(CONVS):
        cid = f"demo-conv-{i:03d}"
        day, hh = date.split(" ")
        h = int(hh[:2])
        t = lambda k: f"{day} {h + k:02d}{hh[2:]} UTC"
        k = 0
        subj = "Question about the analyst role" if ch == "inmail" else ""
        folder = "INMAIL" if ch == "inmail" else "INBOX"
        for j, m in enumerate(before[:1]):
            rows.append([cid, "", ME, ME_URL, name, url(name), t(k), subj if j == 0 else "", m, folder, "No"]); k += 1
        if reply is None:
            for m in after:  # a follow-up with no answer
                rows.append([cid, "", ME, ME_URL, name, url(name), t(k), "", m, folder, "No"]); k += 1
        else:
            rows.append([cid, "", name, url(name), ME, ME_URL, t(k), "", reply, folder, "No"]); k += 1
            for m in after:
                rows.append([cid, "", ME, ME_URL, name, url(name), t(k), "", m, folder, "No"]); k += 1
    # threads that started from an accepted invite
    for j, (name, d, note, acc) in enumerate(INVITES):
        if name in REPLIED_AFTER_INVITE:
            cid = f"demo-conv-inv-{j:03d}"
            rows.append([cid, "", name, url(name), ME, ME_URL, f"{d} 21:00:00 UTC", "", REPLIED_AFTER_INVITE[name],
                         "INBOX", "No"])
    # one unsent draft, which the import must skip
    rows.append(["demo-conv-draft", "", ME, ME_URL, "Nobody Yet", url("Nobody Yet"), "2026-03-21 09:00:00 UTC", "",
                 "Draft I never sent.", "INBOX", "Yes"])
    with open(OUT / "messages.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        w.writerows(rows)

    with open(OUT / "Invitations.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["From", "To", "Sent At", "Message", "Direction", "inviterProfileUrl", "inviteeProfileUrl"])
        for name, d, note, acc in INVITES:
            w.writerow([ME, name, us_date(d), note, "OUTGOING", ME_URL, url(name)])
        w.writerow(["Pat Example", ME, us_date("2026-03-15"), "Hi Sam, saw your post.", "INCOMING", url("Pat Example"), ME_URL])

    with open(OUT / "Connections.csv", "w", newline="", encoding="utf-8") as f:
        f.write("Notes:\n\"When exporting your connection data, you may notice that some of the email addresses are missing.\"\n\n")
        w = csv.writer(f)
        w.writerow(["First Name", "Last Name", "URL", "Email Address", "Company", "Position", "Connected On"])
        people = [c[0] for c in CONVS] + [i[0] for i in INVITES if i[3]]
        for p in people:
            first, last = p.split(" ", 1)
            w.writerow([first, last, url(p), "", "Example Co", "Demo person", "10 Mar 2026"])
    print(f"wrote {OUT}/messages.csv, Invitations.csv, Connections.csv, Profile.csv")


if __name__ == "__main__":
    main()
