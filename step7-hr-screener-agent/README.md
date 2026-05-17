# Step 7 — HR Resume Screener Agent

A complete, autonomous MCP agent that screens resumes, scores candidates,
ranks them, and emails a report to the hiring manager.

This is the **capstone demo** of the workshop — everything from Steps 1–4
combined into one real use case.

---

## Folder Structure

```
step7-hr-screener-agent/
│
├── server.py                   ← MCP server (5 tools + 1 resource + 1 prompt)
├── run_agent.py                ← Autonomous runner
├── job_description.md          ← The role being screened for  ← READ THIS FIRST
├── PROMPT.md                   ← System prompt — keeps the agent focused
├── .env.example                ← Copy to .env, fill in credentials
│
├── candidates/
│   ├── alice_chen.md           ← Strong (8 yrs, FastAPI, K8s, AWS, team lead)
│   ├── carol_okonkwo.md        ← Very strong (PhD MIT, Principal, 12 yrs)
│   ├── eve_johnson.md          ← Good (6 yrs, data engineering focus)
│   ├── david_kim.md            ← Mid-level (4 yrs, solid but below senior)
│   ├── bob_martinez.md         ← Junior (3 yrs, will score low)
│   └── frank_li.md             ← Early career (clear reject)
│
└── templates/
    ├── invitation_template.md  ← What an invitation output looks like
    ├── rejection_template.md   ← What a rejection output looks like
    └── sample_output_email.md  ← Full example of what the agent produces
```

---

## Before You Run

Read these two files first so you know what to expect:
- `job_description.md` — the role the agent is screening for
- `templates/sample_output_email.md` — the output the agent will produce

Install dependencies:
```bash
pip install -r requirements.txt
huggingface-cli login
```

Email is optional — without SMTP config the email prints to console (perfect for demo):
```bash
cp .env.example .env
# Fill in SMTP_USER and SMTP_PASSWORD only if you want real emails
```

---

## Option A — Fully Autonomous (Recommended for Demo)

One command. The agent does everything:

```bash
python run_agent.py
```

With custom options:
```bash
python run_agent.py \
  --folder ./candidates \
  --email  hiring@yourcompany.com \
  --role   "Senior Python Developer" \
  --top    5
```

The agent discovers all 6 resumes, reads and scores each one, ranks them,
and prints (or sends) the hiring manager email. No typing required.

---

## Option B — Interactive via MCP Inspector (Best for Teaching)

Shows students exactly what the agent does at each step.

```bash
mcp dev server.py
# Open http://127.0.0.1:6274
```

Walk through this sequence in the Inspector:

**Step 1 — List resumes**
```json
Tool: list_resumes
{ "folder": "./candidates" }
```
6 files listed. The agent now knows what to process.

**Step 2 — Read a resume**
```json
Tool: read_resume
{ "file_path": "./candidates/alice_chen.md" }
```
Full text extracted, word count shown.

**Step 3 — Score that candidate**
```json
Tool: score_candidate
{
  "resume_text": "[text from step 2]",
  "job_description": "[paste from job_description.md]",
  "candidate_name": "Alice Chen",
  "file_path": "./candidates/alice_chen.md"
}
```
Score ~87, Grade A, breakdown across 5 components shown.

Repeat steps 2–3 for each candidate, then:

**Step 4 — Rank everyone**
```json
Tool: rank_candidates
{
  "scores_json": "[all 6 score objects as JSON list]",
  "top_n": 5
}
```
Alice #1, Carol #2, Eve #3, David #4, Bob #5, Frank #6.

**Step 5 — Send the email**
```json
Tool: send_email
{
  "to_email": "hiring@example.com",
  "subject": "[HR Report] Top Candidates — Senior Python Developer",
  "body": "[compose from the ranking table]"
}
```
Demo mode prints to console. Real email sends if SMTP is configured.

---

## What the Class Sees During the Demo

```
Agent loaded with 5 tools:
 • list_resumes
 • read_resume
 • score_candidate
 • rank_candidates
 • send_email

» Screen all resumes in ./candidates for Senior Python Developer.
  Email the top 5 to hiring@example.com.

<Tool> list_resumes {"folder": "./candidates"}
→ Found 6 files

<Tool> read_resume {"file_path": "./candidates/alice_chen.md"}
→ 487 words extracted

<Tool> score_candidate {"candidate_name": "Alice Chen", ...}
→ Score: 87/100, Grade: A, matched: fastapi, postgresql, kubernetes, aws

<Tool> read_resume {"file_path": "./candidates/carol_okonkwo.md"}
→ 412 words extracted

<Tool> score_candidate {"candidate_name": "Carol Okonkwo", ...}
→ Score: 82/100, Grade: A, matched: fastapi, kubernetes, gcp, machine learning

[... 4 more candidates ...]

<Tool> rank_candidates {"scores_json": "[...]", "top_n": 5}
→ #1 Alice Chen (87), #2 Carol Okonkwo (82), #3 Eve Johnson (71)...

<Tool> send_email {"to_email": "hiring@example.com", ...}
→ [EMAIL PRINTED — DEMO MODE]

Screening complete. 6 candidates processed in 52 seconds.
Top 2 recommended for interview: Alice Chen, Carol Okonkwo.
```

---

## Three Teaching Points to Make

**1. The agent planned the sequence itself.**
You typed one sentence. The agent figured out: list first, then read each one,
score each one, rank, then email. That planning came from the LLM brain —
not from any code you wrote.

**2. Each tool is independent and reusable.**
`send_email` could be used by a completely different agent tomorrow.
`score_candidate` could be called from a web form.
The tools don't know who is calling them. MCP makes them composable.

**3. Demo mode is a feature, not a workaround.**
No SMTP credentials needed to show the full pipeline in class.
The agent behavior is identical whether the email is printed or sent.

---

## Expected Scores

| Candidate | Expected Score | Grade | Recommended Action |
|-----------|---------------|-------|--------------------|
| Alice Chen | 85–90 | A | Invite to interview |
| Carol Okonkwo | 80–85 | A | Invite — discuss seniority level |
| Eve Johnson | 68–75 | B | Hold — strong data focus |
| David Kim | 55–62 | C | Mid-level track consideration |
| Bob Martinez | 38–45 | D | Reject — junior profile |
| Frank Li | 20–28 | F | Reject — early career |

---

## Add Your Own Resumes

Drop any `.md`, `.pdf`, `.docx`, or `.txt` file into `./candidates/`
and run again. The agent picks it up automatically.

Try adding your own CV and see how you score.
