"""
Step 7: HR Resume Screener — MCP Agent
========================================
A complete, production-style MCP server that:
  1. Reads PDF/DOCX resumes from a folder
  2. Scores each candidate against a job description
  3. Ranks all candidates
  4. Emails the top 5 to the hiring manager

Architecture:
  - FastMCP server exposing 5 tools
  - LLM calls the tools in sequence (the agent loop)
  - Email sent via Gmail SMTP (no paid APIs needed)

Tools exposed:
  ┌─────────────────────────────────────────────────────────────────┐
  │ list_resumes(folder)         — list PDF/DOCX files              │
  │ read_resume(file_path)       — extract text from one resume     │
  │ score_candidate(resume, jd)  — LLM-free scoring via keywords    │
  │ rank_candidates(scores_json) — sort and return top N            │
  │ send_email(to, subject, body)— send via Gmail SMTP              │
  └─────────────────────────────────────────────────────────────────┘

Run:
  1. Add resumes to ./sample_resumes/
  2. Set env vars (see .env.example)
  3. mcp dev server.py
  4. Or: python run_agent.py  (runs fully autonomous agent loop)
"""

import os
import json
import glob
import smtplib
import re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from mcp.server.fastmcp import FastMCP

# ── Server init ───────────────────────────────────────────────────────────────
mcp = FastMCP("HR Resume Screener")

# ── Email config from env vars ────────────────────────────────────────────────
SMTP_HOST     = os.getenv("SMTP_HOST",     "smtp.gmail.com")
SMTP_PORT     = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER     = os.getenv("SMTP_USER",     "")   # your Gmail address
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")   # Gmail App Password
FROM_EMAIL    = os.getenv("FROM_EMAIL",    SMTP_USER)


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 1: List resumes in a folder
# ─────────────────────────────────────────────────────────────────────────────
@mcp.tool()
def list_resumes(folder: str = "./sample_resumes") -> str:
    """
    List all PDF and DOCX resume files in a folder.

    Args:
        folder: Path to the folder containing resume files.
                Defaults to ./sample_resumes

    Returns:
        JSON string with list of file paths and count.
    """
    folder_path = Path(folder).expanduser().resolve()

    if not folder_path.exists():
        return json.dumps({
            "error": f"Folder not found: {folder_path}",
            "tip": "Create the folder and add resume files (PDF or DOCX)"
        })

    pdf_files  = list(folder_path.glob("*.pdf"))
    docx_files = list(folder_path.glob("*.docx"))
    txt_files  = list(folder_path.glob("*.txt"))
    all_files  = pdf_files + docx_files + txt_files

    return json.dumps({
        "folder": str(folder_path),
        "total_resumes": len(all_files),
        "files": [str(f) for f in all_files],
        "pdf_count": len(pdf_files),
        "docx_count": len(docx_files),
        "txt_count": len(txt_files),
    }, indent=2)


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 2: Read a single resume (PDF or DOCX)
# ─────────────────────────────────────────────────────────────────────────────
@mcp.tool()
def read_resume(file_path: str) -> str:
    """
    Extract text content from a single PDF or DOCX resume file.

    Args:
        file_path: Full path to the resume file.

    Returns:
        JSON string with extracted text, file name, and character count.
    """
    path = Path(file_path).expanduser().resolve()

    if not path.exists():
        return json.dumps({"error": f"File not found: {file_path}"})

    suffix = path.suffix.lower()
    text = ""
    method = ""

    try:
        if suffix == ".pdf":
            # Try PyMuPDF first (fitz), fall back to pypdf
            try:
                import fitz  # PyMuPDF
                doc = fitz.open(str(path))
                text = "\n".join(page.get_text() for page in doc)
                doc.close()
                method = "PyMuPDF"
            except ImportError:
                try:
                    from pypdf import PdfReader
                    reader = PdfReader(str(path))
                    text = "\n".join(
                        page.extract_text() or "" for page in reader.pages
                    )
                    method = "pypdf"
                except ImportError:
                    return json.dumps({
                        "error": "No PDF library installed. Run: pip install PyMuPDF",
                        "file": path.name
                    })

        elif suffix == ".docx":
            try:
                import docx
                doc = docx.Document(str(path))
                text = "\n".join(para.text for para in doc.paragraphs)
                method = "python-docx"
            except ImportError:
                return json.dumps({
                    "error": "python-docx not installed. Run: pip install python-docx",
                    "file": path.name
                })

        elif suffix in (".txt", ".md"):
            text = path.read_text(encoding="utf-8", errors="replace")
            method = "plain text"

        else:
            return json.dumps({
                "error": f"Unsupported file type: {suffix}",
                "supported": [".pdf", ".docx", ".txt"]
            })

    except Exception as e:
        return json.dumps({"error": f"Failed to read {path.name}: {str(e)}"})

    return json.dumps({
        "file": path.name,
        "file_path": str(path),
        "method": method,
        "char_count": len(text),
        "word_count": len(text.split()),
        "text": text[:8000],  # cap at 8000 chars to stay in context window
        "truncated": len(text) > 8000,
    }, indent=2)


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 3: Score a candidate against a job description
# ─────────────────────────────────────────────────────────────────────────────
@mcp.tool()
def score_candidate(
    resume_text: str,
    job_description: str,
    candidate_name: str = "Unknown",
    file_path: str = "",
) -> str:
    """
    Score a candidate's resume against a job description using keyword matching
    and heuristics. Returns a score from 0 to 100.

    Scoring breakdown:
      - Required skills match      : 0-40 points
      - Experience years detected  : 0-20 points
      - Education keywords         : 0-15 points
      - Seniority signals          : 0-15 points
      - Resume length/quality      : 0-10 points

    Args:
        resume_text:     Extracted text from the resume (use read_resume first).
        job_description: Full text of the job description.
        candidate_name:  Name of the candidate (optional, for reporting).
        file_path:       Original file path (optional, for reporting).

    Returns:
        JSON string with score, breakdown, matched skills, and candidate info.
    """
    text_lower = resume_text.lower()
    jd_lower   = job_description.lower()

    # ── Extract required skills from JD ──────────────────────────────────────
    # Common tech skill keywords to search for
    all_tech_skills = [
        "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust",
        "react", "vue", "angular", "node.js", "django", "flask", "fastapi",
        "sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
        "docker", "kubernetes", "aws", "azure", "gcp", "terraform", "ci/cd",
        "machine learning", "deep learning", "nlp", "llm", "pytorch", "tensorflow",
        "pandas", "numpy", "scikit-learn", "spark", "hadoop",
        "rest api", "graphql", "microservices", "agile", "scrum",
        "git", "linux", "bash", "html", "css",
        "data analysis", "data science", "data engineering",
        "product management", "leadership", "communication",
    ]

    # Skills mentioned in the JD
    required_skills = [s for s in all_tech_skills if s in jd_lower]
    if not required_skills:
        # Extract words of 3+ chars from JD as pseudo-skills
        required_skills = list(set(
            w for w in re.findall(r'\b[a-z]{3,}\b', jd_lower)
            if w not in {"and", "the", "for", "with", "this", "that", "will", "are",
                         "you", "our", "your", "have", "from", "they", "their"}
        ))[:20]

    # Score: skill match (0-40)
    matched_skills = [s for s in required_skills if s in text_lower]
    skill_ratio    = len(matched_skills) / max(len(required_skills), 1)
    skill_score    = round(skill_ratio * 40)

    # Score: experience years (0-20)
    year_matches = re.findall(
        r'(\d+)\+?\s*(?:years?|yrs?)(?:\s+of)?\s*(?:experience|exp)?',
        text_lower
    )
    max_years   = max((int(y) for y in year_matches), default=0)
    exp_score   = min(20, max_years * 4)  # 4 pts per year, cap at 20

    # Score: education (0-15)
    edu_keywords = {
        "phd": 15, "doctorate": 15, "master": 12, "msc": 12, "mba": 10,
        "bachelor": 8, "bsc": 8, "b.s.": 8, "b.e.": 8,
        "university": 5, "college": 4, "degree": 3,
    }
    edu_score = 0
    for kw, pts in edu_keywords.items():
        if kw in text_lower:
            edu_score = max(edu_score, pts)

    # Score: seniority signals (0-15)
    senior_keywords = {
        "senior": 15, "lead": 14, "principal": 15, "staff": 13,
        "architect": 15, "manager": 10, "director": 12, "vp": 14,
        "head of": 13, "chief": 14, "junior": 2, "intern": 1,
        "mid-level": 7, "mid level": 7,
    }
    seniority_score = 0
    for kw, pts in senior_keywords.items():
        if kw in text_lower:
            seniority_score = max(seniority_score, pts)

    # Score: resume quality (0-10) — proxy: word count, structured sections
    wc = len(resume_text.split())
    quality_score = 5 if wc > 200 else 2
    quality_score += 3 if any(
        kw in text_lower
        for kw in ["experience", "education", "skills", "projects", "achievements"]
    ) else 0
    quality_score += 2 if any(
        kw in text_lower
        for kw in ["github", "linkedin", "portfolio", "publication"]
    ) else 0

    total_score = skill_score + exp_score + edu_score + seniority_score + quality_score

    # Try to extract candidate name and email from resume if not provided
    extracted_name  = candidate_name
    extracted_email = ""

    if candidate_name == "Unknown":
        # Use filename as fallback name
        if file_path:
            stem = Path(file_path).stem
            extracted_name = stem.replace("_", " ").replace("-", " ").title()

    # Email pattern extraction
    email_match = re.search(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b', resume_text)
    if email_match:
        extracted_email = email_match.group()

    return json.dumps({
        "candidate": extracted_name,
        "email": extracted_email,
        "file": Path(file_path).name if file_path else "",
        "total_score": total_score,
        "max_possible": 100,
        "grade": (
            "A" if total_score >= 80 else
            "B" if total_score >= 65 else
            "C" if total_score >= 50 else
            "D" if total_score >= 35 else
            "F"
        ),
        "breakdown": {
            "skills_match":  f"{skill_score}/40",
            "experience":    f"{exp_score}/20",
            "education":     f"{edu_score}/15",
            "seniority":     f"{seniority_score}/15",
            "quality":       f"{quality_score}/10",
        },
        "matched_skills": matched_skills,
        "years_of_experience_detected": max_years,
        "required_skills_count": len(required_skills),
    }, indent=2)


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 4: Rank candidates and return top N
# ─────────────────────────────────────────────────────────────────────────────
@mcp.tool()
def rank_candidates(scores_json: str, top_n: int = 5) -> str:
    """
    Rank a list of candidate scores and return the top N candidates.

    Args:
        scores_json: JSON string — a list of score objects from score_candidate.
                     Each object must have at least 'candidate' and 'total_score'.
        top_n:       Number of top candidates to return (default: 5).

    Returns:
        JSON string with ranked list, summary stats, and a formatted table.
    """
    try:
        candidates = json.loads(scores_json)
        if not isinstance(candidates, list):
            candidates = [candidates]
    except json.JSONDecodeError as e:
        return json.dumps({"error": f"Invalid JSON: {e}"})

    if not candidates:
        return json.dumps({"error": "No candidates provided"})

    # Sort descending by total_score
    ranked = sorted(candidates, key=lambda c: c.get("total_score", 0), reverse=True)
    top    = ranked[:top_n]

    # Build summary table
    table_lines = ["Rank | Candidate                    | Score | Grade | Key Skills"]
    table_lines.append("-----|------------------------------|-------|-------|-----------")
    for i, c in enumerate(top, 1):
        name   = c.get("candidate", "Unknown")[:28].ljust(28)
        score  = str(c.get("total_score", 0)).rjust(5)
        grade  = c.get("grade", "?")
        skills = ", ".join(c.get("matched_skills", [])[:3]) or "N/A"
        table_lines.append(f"  {i}  | {name} | {score} | {grade:5} | {skills}")

    avg_score = round(sum(c.get("total_score", 0) for c in ranked) / len(ranked), 1)

    return json.dumps({
        "total_candidates_evaluated": len(ranked),
        "top_n_requested": top_n,
        "top_candidates": top,
        "all_candidates_ranked": ranked,
        "statistics": {
            "highest_score": ranked[0].get("total_score", 0) if ranked else 0,
            "lowest_score":  ranked[-1].get("total_score", 0) if ranked else 0,
            "average_score": avg_score,
        },
        "formatted_table": "\n".join(table_lines),
    }, indent=2)


# ─────────────────────────────────────────────────────────────────────────────
# TOOL 5: Send email via SMTP
# ─────────────────────────────────────────────────────────────────────────────
@mcp.tool()
def send_email(
    to_email: str,
    subject: str,
    body: str,
    cc_email: str = "",
) -> str:
    """
    Send an email via Gmail SMTP.

    Requires environment variables:
      SMTP_USER     — your Gmail address (e.g. you@gmail.com)
      SMTP_PASSWORD — Gmail App Password (NOT your regular password)
                      Get it at: https://myaccount.google.com/apppasswords
                      (Requires 2FA to be enabled on your Gmail account)

    Args:
        to_email:  Recipient email address.
        subject:   Email subject line.
        body:      Email body (plain text, can include newlines).
        cc_email:  Optional CC email address.

    Returns:
        JSON string with success status and delivery info.
    """
    if not SMTP_USER or not SMTP_PASSWORD:
        # Demo mode: print email instead of sending
        print("\n" + "="*60)
        print(f"[DEMO MODE] Email would be sent to: {to_email}")
        print(f"Subject: {subject}")
        print("-"*60)
        print(body)
        print("="*60 + "\n")
        return json.dumps({
            "status": "demo_mode",
            "message": (
                "Email printed to console (SMTP not configured). "
                "Set SMTP_USER and SMTP_PASSWORD env vars to send real emails."
            ),
            "to": to_email,
            "subject": subject,
        })

    try:
        msg = MIMEMultipart("alternative")
        msg["From"]    = FROM_EMAIL
        msg["To"]      = to_email
        msg["Subject"] = subject
        if cc_email:
            msg["Cc"] = cc_email

        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            recipients = [to_email] + ([cc_email] if cc_email else [])
            server.sendmail(FROM_EMAIL, recipients, msg.as_string())

        return json.dumps({
            "status": "sent",
            "to": to_email,
            "cc": cc_email or None,
            "subject": subject,
            "message": "Email sent successfully via Gmail SMTP",
        })

    except smtplib.SMTPAuthenticationError:
        return json.dumps({
            "status": "error",
            "error": "Authentication failed. Check SMTP_USER and SMTP_PASSWORD.",
            "tip": "Gmail requires an App Password, not your regular password. "
                   "Enable 2FA then generate one at: https://myaccount.google.com/apppasswords"
        })
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e)})


# ─────────────────────────────────────────────────────────────────────────────
# RESOURCE: Job description template
# ─────────────────────────────────────────────────────────────────────────────
@mcp.resource("hr://job-description-template")
def job_description_template() -> str:
    """A sample Senior Python Developer job description for testing."""
    return """
Senior Python Developer — Job Description

We are looking for a Senior Python Developer with 5+ years of experience
to join our backend engineering team.

Required Skills:
  - Python (5+ years, senior level)
  - FastAPI or Django (REST API development)
  - PostgreSQL or MySQL (database design and optimization)
  - Docker and Kubernetes (containerization and orchestration)
  - AWS or GCP (cloud infrastructure)
  - Git (version control, PR workflows)

Nice to Have:
  - Machine learning or data science background
  - Experience with Redis, Celery, or message queues
  - CI/CD pipeline experience (GitHub Actions, Jenkins)
  - GraphQL API design

Soft Skills:
  - Strong communication and leadership
  - Experience mentoring junior developers
  - Agile/Scrum team experience

Education:
  - Bachelor's degree in Computer Science, Engineering, or equivalent experience

Responsibilities:
  - Design and build scalable backend services
  - Lead technical discussions and code reviews
  - Mentor junior team members
  - Collaborate with product and design teams
    """.strip()


# ─────────────────────────────────────────────────────────────────────────────
# PROMPT: Full screening workflow
# ─────────────────────────────────────────────────────────────────────────────
@mcp.prompt()
def screening_workflow(
    folder: str = "./sample_resumes",
    hiring_manager_email: str = "hiring@company.com",
    role: str = "Senior Python Developer",
) -> str:
    """
    Full HR screening workflow prompt.
    Instructs the agent to run the entire pipeline end-to-end.

    Args:
        folder: Path to folder containing resume files.
        hiring_manager_email: Email to send the final report to.
        role: Job role being hired for.
    """
    return f"""
You are an AI HR Screening Agent. Your task is to screen all resumes for the 
"{role}" position and email a ranked summary to the hiring manager.

Follow these steps EXACTLY in order:

STEP 1 — LIST RESUMES
Call: list_resumes(folder="{folder}")
Note the total count and all file paths.

STEP 2 — READ AND SCORE EACH RESUME
For each file in the list:
  a) Call: read_resume(file_path="<path>")
  b) Call: score_candidate(
       resume_text=<extracted text>,
       job_description=<use the job description resource at hr://job-description-template>,
       candidate_name=<infer from filename or text>,
       file_path=<path>
     )
  c) Store the score result.

STEP 3 — RANK ALL CANDIDATES
Collect all score objects into a JSON list, then call:
  rank_candidates(scores_json="<json list>", top_n=5)

STEP 4 — COMPOSE AND SEND EMAIL
Call: send_email(
  to_email="{hiring_manager_email}",
  subject="[HR Report] Top 5 Candidates for {role}",
  body=<compose a professional email with:
    - Introduction paragraph
    - The formatted ranking table
    - Brief notes on each top candidate's strengths
    - Recommended next steps (e.g. phone screen)
    - Your sign-off as AI Screening Agent
  >
)

IMPORTANT RULES:
- Process ALL resumes, not just a sample.
- If a file fails to read, note the error and continue with others.
- Be objective. Base your assessment solely on the scoring tool output.
- The email should be professional, concise, and immediately actionable.

Begin now with Step 1.
    """.strip()


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    mcp.run()
