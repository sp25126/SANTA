"""Batch 2: 30-day remote sweep genuine fits (#698, #747, #387, #257). Same mailer safeguards."""
import json, pathlib, sys
sys.path.insert(0, '.')
from mailer import send_drafts

RESUME = str(pathlib.Path('Saumya_Patel_Resume (2).pdf').resolve())
LINKS = "Portfolio: https://webrox.xyz | GitHub: https://github.com/sp25126 | Demo (2 min): https://youtu.be/aZr25Oo_l4o"

DRAFTS = [
 dict(to_email="apurva.jaiswal@omnibound.ai", company="Omnibound AI (GradSPro #698)", category="job_application",
      subject="Backend AI Developer application - Saumya Patel (RAG, LLM agents, FastAPI interest)",
      body=f"""Hi Apurva,

Saw the Backend AI Developer opening at Omnibound - remote (India), Python/FastAPI/Django REST, RAG, LLMs, AI agents, vector DBs. The AI-backend half of that list is exactly where my recent work sits, so I wanted to write even though I'll be honest about the Python depth below.

I'm Saumya Patel, Ahmedabad-based. The last several months I've built: an email-enrichment platform (pipeline + APIs), an AI interviewing agent evaluating candidates from resumes/GitHub, and an enterprise assistant with document vaults, role-based access and multi-step agent workflows. Underneath: LLM APIs (OpenAI/Gemini), RAG with Qdrant, n8n orchestration, Node/TypeScript services and React frontends. SQL relational stores I'm comfortable with; Mongo less so.

Honest gap: my production backend language so far has been Node/TypeScript more than Python - FastAPI/Django I've worked with lightly, LangChain barely. RAG/agent architecture, embeddings and retrieval design I can speak to from building it, and Python is very much on my learning list this year. If that mix is useful, I'd love a conversation; if the 2+ years Python is a hard filter, I understand completely.

{LINKS}

Resume attached. Immediate joiner.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
 dict(to_email="hr@vindaloosofttech.com", company="Vindaloo Softtech (GradSPro #747)", category="job_application",
      subject="AI Bot Developer application - Saumya Patel (LLM chatbots, prompting, Ahmedabad/hybrid)",
      body=f"""Hello Vindaloo team,

Your AI Bot Developer / AI Engineer opening (Ahmedabad / hybrid / remote) is very close to the work I've been doing for the last few months - LLM chatbots, prompt engineering, agent workflows and API integrations, just under a relative's lab roof instead of a job title.

I'm Saumya Patel, Ahmedabad-based, so hybrid/EST overlap is workable. Builds you can judge me by: an AI interviewing agent that evaluates candidates from resumes and GitHub profiles, an email-enrichment platform with automated lead workflows, and an enterprise assistant with multi-step flows and role-based access. Stack day to day: OpenAI/Gemini APIs, prompt/workflow design, n8n automation, RAG (Qdrant), Node/TypeScript APIs and React frontends.

Honest note: Python/FastAPI is lighter in my background than Node - I've built the same patterns (REST, LLM integrations, DB-backed agents) mostly in TypeScript so far. Chatbot/prompt/agent depth is the strong suit I'd bring on day one.

{LINKS}

Resume attached. Happy to talk this week.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
 dict(to_email="isha.yadav@sundaylabs.io", company="SundayLabs (GradSPro #387)", category="job_application",
      subject="Full Stack Developer application - Saumya Patel (React.js, Node.js, TypeScript, Remote)",
      body=f"""Hi Isha,

Saw the Full Stack Developer (React.js + Node.js + React Native) remote opening. React/Node/TypeScript and REST APIs are my daily stack, so I'm writing - with two honest upfront notes: my formal years count is below 3+, and React Native is the one skill on your list I haven't shipped with yet (web React I have, extensively).

What I have instead of the years on paper: a dense recent stretch of building full-stack products solo and in a small lab - a live site-review platform (stage.entrext.com), an email-enrichment product, an AI interviewing agent, and an enterprise assistant with auth/roles/document vaults. React + TypeScript frontends, Node/Express-style APIs, relational DBs, deployed and used by real people. Mobile I've approached via responsive web so far; React Native would be a learning curve I'm genuinely keen on, not a pretend-known.

{LINKS}

Resume attached. Immediate joiner. If the experience bar has any flex for portfolio strength, I'd welcome a short technical chat.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
 dict(to_email="hr@giniedigital.com", company="Ginie Digital (GradSPro #257)", category="job_application",
      subject="Backend Developer (Node.js) application - Saumya Patel (TypeScript, Express, REST)",
      body=f"""Hello Ginie Digital team,

Saw your Backend Developer (Node.js) remote opening - Node + TypeScript, Express, REST APIs, Mongo/MySQL/Postgres, auth and API security. That list maps well onto the backends I've been building, even if my years-count is still below the 4-5 requested. I'd rather say that plainly and let the work speak.

I'm Saumya Patel, Ahmedabad-based. Recent backends from my builds: auth with role-based access and clearance levels, document-vault/drives APIs, email-enrichment and lead pipelines, and LLM workflow services (OpenAI/Gemini APIs, n8n orchestration, RAG with Qdrant), all in Node/TypeScript with relational stores. Redis, AWS and CI/CD depth are still growing for me - Git-based deployment I do routinely, the rest I'm learning in the open.

{LINKS}

Resume attached. If a small backend task would help you judge fit, I'm glad to do one.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
]

for d in DRAFTS:
    d["attach_path"] = RESUME
    d.setdefault("to_name", "")

if __name__ == "__main__":
    p = pathlib.Path('gradspro_email_drafts.json')
    old = json.loads(p.read_text(encoding='utf-8')) if p.exists() else []
    p.write_text(json.dumps(old + [{k: v for k, v in d.items() if k != 'attach_path'} for d in DRAFTS], indent=2), encoding='utf-8')
    print(send_drafts(DRAFTS, max_send=len(DRAFTS), dry_run=False))
