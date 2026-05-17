"""
run_agent.py — Autonomous HR Screener Agent
=============================================
Runs the full resume screening pipeline autonomously:
  1. Starts the MCP server as a subprocess
  2. Connects a Tiny Agent to it
  3. Triggers the full screening workflow via the prompt
  4. Agent loops until email is sent

This is the "watch it run" demo for the workshop.

Usage:
  python run_agent.py
  python run_agent.py --folder ./my_resumes --email hr@company.com --role "Data Scientist"

Requirements:
  pip install huggingface_hub[mcp] mcp[cli]
  huggingface-cli login
"""

import argparse
import os
import sys
import subprocess
import json
import tempfile
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="HR Resume Screener Agent")
    parser.add_argument("--folder",  default="./sample_resumes",      help="Folder with resumes")
    parser.add_argument("--email",   default="hiring@example.com",    help="Hiring manager email")
    parser.add_argument("--role",    default="Senior Python Developer",help="Job role")
    parser.add_argument("--top",     type=int, default=5,             help="Top N candidates")
    args = parser.parse_args()

    # Resolve folder path
    folder = str(Path(args.folder).resolve())
    if not Path(folder).exists():
        print(f"⚠ Resume folder not found: {folder}")
        print(f"  Creating it and adding sample resumes for demo...")
        Path(folder).mkdir(parents=True)
        _create_sample_resumes(folder)

    # Build agent.json pointing to local MCP server
    server_py = str(Path(__file__).parent / "server.py")
    agent_config = {
        "model": "Qwen/Qwen2.5-72B-Instruct",
        "provider": "nebius",
        "servers": [
            {
                "type": "stdio",
                "command": "python",
                "args": [server_py],
                "env": {
                    "SMTP_USER":     os.getenv("SMTP_USER", ""),
                    "SMTP_PASSWORD": os.getenv("SMTP_PASSWORD", ""),
                    "FROM_EMAIL":    os.getenv("FROM_EMAIL", os.getenv("SMTP_USER", "")),
                }
            }
        ]
    }

    # Write temp agent.json
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, dir="/tmp"
    ) as f:
        json.dump(agent_config, f, indent=2)
        agent_json_path = f.name

    print("\n" + "="*65)
    print("  🤖 HR Resume Screener Agent — Starting")
    print("="*65)
    print(f"  Folder : {folder}")
    print(f"  Email  : {args.email}")
    print(f"  Role   : {args.role}")
    print(f"  Top N  : {args.top}")
    print("="*65)
    print()
    print("  The agent will now:")
    print("  1. List all resumes in the folder")
    print("  2. Read and score each one")
    print("  3. Rank candidates")
    print("  4. Email the top 5 to the hiring manager")
    print()
    print("  Watch the agent loop in action below:")
    print("-"*65 + "\n")

    # Compose the initial user message
    user_message = (
        f"Screen all resumes in '{folder}' for the '{args.role}' position. "
        f"Score all candidates, rank them, and email the top {args.top} "
        f"to the hiring manager at {args.email}. "
        f"Use the job description from the resource hr://job-description-template. "
        f"Follow the full screening workflow from the 'screening_workflow' prompt."
    )

    try:
        subprocess.run(
            ["tiny-agents", "run", agent_json_path, "--input", user_message],
            check=False
        )
    except FileNotFoundError:
        print("ERROR: tiny-agents not found.")
        print("Install it: pip install 'huggingface_hub[mcp]>=0.32.0'")
        sys.exit(1)
    finally:
        Path(agent_json_path).unlink(missing_ok=True)


def _create_sample_resumes(folder: str):
    """Create realistic sample text resumes for demo/testing."""
    samples = [
        ("alice_chen.txt", """
Alice Chen
Email: alice.chen@email.com | LinkedIn: linkedin.com/in/alicechen | GitHub: github.com/alicechen

SUMMARY
Senior Python Developer with 8 years of experience building scalable backend systems.
Led teams of 5-10 engineers. Strong background in distributed systems and cloud architecture.

EXPERIENCE
Senior Software Engineer — TechCorp Inc (2019–Present, 5 years)
  - Designed and built FastAPI microservices handling 10M+ daily requests
  - Led migration from monolith to Kubernetes-orchestrated microservices on AWS
  - Mentored team of 6 junior developers, led weekly code reviews
  - Reduced API latency by 40% through PostgreSQL query optimization and Redis caching

Software Engineer — StartupXYZ (2016–2019, 3 years)
  - Built Django REST APIs for e-commerce platform (200k+ users)
  - Implemented Docker containerization and CI/CD pipelines with GitHub Actions
  - Worked with MySQL, Celery, and RabbitMQ

EDUCATION
M.Sc. Computer Science — Stanford University (2016)
B.Sc. Computer Engineering — UC Berkeley (2014)

SKILLS
Python, FastAPI, Django, PostgreSQL, MySQL, Redis, Docker, Kubernetes,
AWS (EC2, RDS, Lambda, S3), GCP, Terraform, Git, GitHub Actions, GraphQL,
Machine Learning basics, Pandas, NumPy, Agile/Scrum, Leadership, Mentoring
        """),
        ("bob_martinez.txt", """
Bob Martinez
bob.martinez@gmail.com | github.com/bobm

ABOUT ME
Python developer, 3 years experience. Looking for my next opportunity.

WORK HISTORY
Junior Python Developer — Web Agency (2021–Present)
  - Built Django web apps for clients
  - Used PostgreSQL and basic Docker
  - Collaborated with frontend team

Intern — Local Startup (2020–2021)
  - Python scripts and data processing with Pandas
  - Wrote unit tests

EDUCATION
Bachelor of Science in Computer Science — State University (2020)

SKILLS
Python, Django, PostgreSQL, Docker, Git, HTML, CSS, JavaScript, Pandas
        """),
        ("carol_okonkwo.txt", """
Dr. Carol Okonkwo, PhD
carol.okonkwo@research.edu

ACADEMIC & PROFESSIONAL BACKGROUND
Principal Engineer and researcher with 12 years of experience.
PhD in Distributed Systems. Published 15+ peer-reviewed papers.
Led engineering teams at FAANG company.

EXPERIENCE
Principal Software Engineer — BigTech Co (2017–Present, 7 years)
  - Architected distributed ML inference platform serving 50M+ users
  - Led team of 12 engineers across 3 time zones
  - Python, PyTorch, FastAPI, Kubernetes, AWS, Spark, Kafka

Senior Engineer — Research Lab (2012–2017, 5 years)
  - Built large-scale data pipelines in Python and Scala
  - Published research on distributed systems reliability

EDUCATION
PhD Computer Science — MIT (2012) — Distributed Systems
B.S. Computer Science — Caltech (2007)

SKILLS
Python (expert), FastAPI, Django, PyTorch, TensorFlow, Kubernetes, Docker,
AWS, GCP, Azure, PostgreSQL, MongoDB, Redis, Spark, Kafka, Terraform,
Machine Learning, NLP, LLM fine-tuning, Leadership, Architecture design
        """),
        ("david_kim.txt", """
David Kim
david.kim@email.com

EXPERIENCE
Backend Developer — Fintech Startup (2020–Present, 4 years)
  - Built REST APIs in Python/FastAPI for payment processing
  - PostgreSQL database design and optimization
  - AWS deployment and Docker containerization
  - Implemented real-time features with Redis and WebSockets

Junior Developer — Agency (2018–2020, 2 years)
  - Python scripting and automation
  - MySQL databases

EDUCATION
Bachelor of Engineering, Software Engineering — University (2018)

SKILLS
Python, FastAPI, PostgreSQL, MySQL, Redis, Docker, AWS, Git, Agile
GCP basics, CI/CD, REST API design
        """),
        ("eve_johnson.txt", """
Eve Johnson | eve@johnson.io | linkedin.com/in/evejohnson

Senior Data Engineer & Python Developer — 6 years experience

PROFESSIONAL EXPERIENCE
Senior Data Engineer — Analytics Corp (2021–Present)
  - Built ETL pipelines in Python processing 5TB daily
  - Spark, Hadoop, Airflow, Kafka for data infrastructure
  - AWS (S3, Glue, Redshift, Lambda)
  - PostgreSQL and Elasticsearch for analytics

Python Developer — Consulting (2018–2021)
  - Django APIs, PostgreSQL, Docker
  - Machine learning model deployment (scikit-learn, PyTorch)
  - Mentored 3 junior engineers

EDUCATION
M.Sc. Data Science — Columbia University (2018)
B.Sc. Statistics — NYU (2016)

SKILLS
Python, Spark, Airflow, Kafka, FastAPI, Django, PostgreSQL, Elasticsearch,
Docker, Kubernetes, AWS, scikit-learn, PyTorch, Pandas, NumPy, SQL,
Git, CI/CD, Agile, Data modeling, Machine learning
        """),
        ("frank_li.txt", """
Frank Li
frank.li@gmail.com

EXPERIENCE
Software Developer (2022–Present, 2 years)
  - Python web development
  - Used Django for company internal tools
  - Basic SQL with SQLite and MySQL
  - Git version control

EDUCATION
Associate Degree in Information Technology (2022)

SKILLS
Python, Django, SQL, Git, HTML, CSS, some JavaScript
Currently learning Docker and AWS
        """),
    ]

    for filename, content in samples:
        filepath = Path(folder) / filename
        filepath.write_text(content.strip())

    print(f"  ✓ Created {len(samples)} sample resumes in {folder}")


if __name__ == "__main__":
    main()
