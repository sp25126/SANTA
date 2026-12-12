"""Batch 3: next 6 email-applyable GradSPro leads to reach 20 mails/day. Same mailer safeguards."""
import json, pathlib, sys
sys.path.insert(0, '.')
from mailer import send_drafts

RESUME = str(pathlib.Path('Saumya_Patel_Resume (2).pdf').resolve())
LINKS = "Portfolio: https://webrox.xyz | GitHub: https://github.com/sp25126 | Demo (2 min): https://youtu.be/aZr25Oo_l4o"

DRAFTS = [
 dict(to_email="harshini.p@nityainc.com", company="Nitya Software Solutions (GradSPro #1135)", category="job_application",
      subject="Full Stack Developer application - Saumya Patel (React.js + Node.js, REST APIs)",
      body=f"""Hi Harshini,

Saw the Full Stack Developer opening at Nitya Software Solutions (1-3 years, React.js frontend, Node.js/Python backend, REST APIs, MySQL/Mongo/PostgreSQL). That's a close match to my day-to-day stack.

I'm Saumya Patel, Ahmedabad-based (happy to discuss the Hyderabad WFO practicalities if my profile fits). I build full-stack products end to end: a live website-review platform (stage.entrext.com), an email-enrichment product, an AI interviewing agent, and an enterprise assistant with auth/roles/document vaults. Frontend in React/TypeScript, backend Node APIs, relational DBs underneath.

{LINKS}

Resume attached. Happy to do a small task or a quick call.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
 dict(to_email="hr@multiqos.com", company="MultiQoS Technologies (GradSPro #1083)", category="job_application",
      subject="AI/ML Developer application - Saumya Patel (GenAI, RAG, LLM deployment; Ahmedabad)",
      body=f"""Hello MultiQoS team,

Saw you are hiring an AI/ML Developer in Ahmedabad with GenAI, LLMs, NLP, RAG and prompt engineering. The applied-AI half of that is exactly my recent work - building and deploying AI-driven products: an AI interviewing agent, an email-enrichment platform, and an enterprise assistant with multi-step agent flows, document retrieval (Qdrant/vector) and role-based access.

Honest gaps against your list: Python is my second language behind TypeScript, and TensorFlow/PyTorch/MLOps depth is lighter than my LLM/RAG/prompt-engineering depth. Where I'm strong is shipping AI features into working products with APIs behind them - which is most of what the GenAI part of your stack needs day to day.

I'm Ahmedabad-based, so location is a non-issue.

{LINKS}

Resume attached. Would welcome a conversation.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
 dict(to_email="atuls@digipeddle.in", company="Digipeddle Technologies (GradSPro #953)", category="job_application",
      subject="Full Stack Developer application - Saumya Patel (React/Next.js, Node, AI integration)",
      body=f"""Hi Atul,

Saw Digipeddle's Full Stack Developer opening (React.js/Next.js, Node.js, MySQL/MongoDB, REST APIs, AWS and AI integration preferred, international projects). The preferred-skills list reads like my recent work more than my formal CV does.

I'm Saumya Patel, Ahmedabad-based (glad to discuss Pune WFO logistics if there's a fit). Shipping end-to-end: STAGE (stage.entrext.com) live review platform, an email-enrichment SaaS-style product, an AI interviewing agent, and an enterprise assistant - React/Next.js/TypeScript front, Node APIs, relational/NoSQL stores, LLM workflows (n8n, RAG) integrated where they earn their place.

{LINKS}

Resume attached. Equivalent practical experience is my route in - happy to prove it on a task.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
 dict(to_email="hr@centous.com", company="Centous Technologies (GradSPro #1231)", category="job_application",
      subject="Full Stack Developer application - Saumya Patel (React.js, Node.js; Ahmedabad)",
      body=f"""Hello Centous team,

Saw your openings for Full Stack Developer (React.js, Node.js, 2-4 years) in Ahmedabad. I'm Ahmedabad-based and the stack is my daily one, so I'm writing.

I'm Saumya Patel. Recent end-to-end builds: STAGE (stage.entrext.com), a live website-review/collaboration platform; an AI interviewing agent; an email-enrichment platform; and an enterprise assistant with auth, roles and document storage. React/TypeScript frontends, Node APIs, responsive and scalable by necessity since I ship solo. Angular I've touched lightly - React is where my depth is.

{LINKS}

Resume attached. Formal years are under your range; shipped product is what I have instead. A short call or task would settle fit quickly.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
 dict(to_email="jyoti.singh@slic.net.in", company="SLIC (GradSPro #893)", category="job_application",
      subject="Full-Stack AI Engineer (Logistics) application - Saumya Patel (AI workflows + APIs)",
      body=f"""Hi Jyoti,

Saw SLIC's Full-Stack AI Engineer opening for logistics solutions (Surat) - end-to-end workflows for booking/planning/dispatch/tracking, scalable APIs, and AI-powered automation. Workflow-and-API building is my core recent work, though logistics domain is new to me.

I'm Saumya Patel, Ahmedabad-based (happy to discuss Surat location practicalities). Builds: an email-enrichment platform with automated lead pipelines, an AI interviewing agent, an enterprise assistant with multi-step flows, and STAGE (stage.entrext.com). Node/TypeScript APIs, React frontends, LLM/n8n automation inside. The pattern - integrate systems, automate the manual steps, put a clean UI on it - transfers directly to TMS/WMS-style workflows, and I'd ramp on domain specifics fast.

{LINKS}

Resume attached.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
 dict(to_email="hr@vrt9.com", company="VRT Management Group (GradSPro #1042)", category="job_application",
      subject="AI & ML Intern application - Saumya Patel (AI automation tools, real-world apps)",
      body=f"""Hello VRT team,

Saw your AI & ML Intern opening (Hyderabad, on-site, full-time with performance-based opportunity). The role description - knowledge of AI tools, researching/evaluating automation tools, applying them to real business applications - is honestly the work I've been doing for months, just without the intern title.

I'm Saumya Patel, Ahmedabad-based (happy to discuss Hyderabad logistics). I've built an AI interviewing agent, an email-enrichment/automation platform, and an enterprise assistant, using LLM APIs, n8n workflows and RAG pipelines daily. Evaluating which AI tool actually earns its place in a workflow is a normal part of my build process by now.

{LINKS}

Resume attached. Immediate joiner from my side.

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
    p.write_text(json.dumps(old + [{k: v for k, v in d.items() if k != 'attach_path'} for d in DRAFTS], indent=2), encoding="utf-8")
    print(send_drafts(DRAFTS, max_send=len(DRAFTS), dry_run=False))
