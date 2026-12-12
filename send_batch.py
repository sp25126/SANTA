"""One-off batch: tailored applications to remaining relevant GradSPro leads.
Uses mailer.send_drafts (60-90s delays from config.py, dedupe via sent_log, resume attached).
"""
import json, pathlib, sys
sys.path.insert(0, '.')
from mailer import send_drafts

RESUME = str(pathlib.Path('Saumya_Patel_Resume (2).pdf').resolve())
LINKS = "Portfolio: https://webrox.xyz | GitHub: https://github.com/sp25126 | Demo (2 min): https://youtu.be/aZr25Oo_l4o"

DRAFTS = [
 dict(to_email="sushma.s@codinglimits.com", company="Codinglimits (GradSPro #904)", category="job_application",
      subject="Node.js Backend Developer application - Saumya Patel (TypeScript, REST APIs)",
      body=f"""Hi Sushma,

Saw the Node.js Backend Developer opening - 100% remote, Node/NestJS, FastAPI and REST APIs, Mongo/Postgres. Writing because the API side is home turf for me, even if my years count is still catching up with my build count.

I'm Saumya Patel, Ahmedabad-based. I build the backends for the products I ship: auth and role-based access, vault/document APIs, enrichment and lead pipelines, and a lot of LLM workflow services (OpenAI/Gemini APIs, orchestration with n8n, retrieval with Qdrant). Node with TypeScript is my default, REST design is not a struggle, and I've worked with SQLite/Postgres-style relational stores.

Honest gaps: NestJS and FastAPI I've used lightly rather than in production, and Mongo less than relational DBs. I'd rather say that upfront than oversell - both are learnable quickly for me given Node/Python basics already in place.

{LINKS}

Resume attached. Happy to do a small backend task if that proves fit better than this note.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
 dict(to_email="hr@taxperts.com.au", company="Sourabh Softsourcing (GradSPro #1008)", category="job_application",
      subject="AI Engineer (Agentic / Multimodal AI) - Saumya Patel, Ahmedabad",
      body=f"""Hello,

Your AI/ML Engineer opening in Ahmedabad caught my eye - autonomous agents, multimodal pipelines and intelligent automation is almost a description of the last few months of my work, minus the formal title.

I'm Saumya Patel, based in Ahmedabad, so on-site is not a problem. I've built an AI interviewing agent (scores candidates from resumes/GitHub), an email-enrichment platform with automated lead workflows, and an enterprise assistant with multi-step agent flows, document vaults and clearance levels. Day to day: LLM APIs, multi-step agent workflows, RAG pipelines (Qdrant), n8n orchestration, Node/TypeScript services, and React frontends to put a face on them. The multimodal/3D side interests me too - I work with Three.js/WebGL and have been experimenting with generated content pipelines.

Where I'm still growing is formal ML training/fine-tuning depth - my strength so far is building production-style agentic systems on top of models, which is most of what your post describes day to day.

{LINKS}

Resume attached. Would love 20 minutes to talk through your pipeline work.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
 dict(to_email="developer@tririd.com", company="TRIRID Technologies (GradSPro #994)", category="job_application",
      subject="Full Stack Developer application - Saumya Patel (React/Next.js + Node)",
      body=f"""Hi TRIRID team,

Saw your Full Stack Developer opening for 6 months - 1 year experience in Ahmedabad. That range is close to my own hands-on building time, and the stack (React/Next.js, Node, REST APIs, databases) is exactly what I work in daily.

I'm Saumya Patel from Ahmedabad. Instead of a long conventional CV story, the practical version: I've shipped a live site-review platform (stage.entrext.com), an email-enrichment product, an AI interviewing agent and an enterprise assistant with auth, roles and document storage. Frontend in React/Next.js/TypeScript, backend Node APIs, data in SQLite/Postgres-style stores. I debug my own code in production too - comes with building solo.

{LINKS}

Resume attached. If a short technical chat or small task would help, I'm available this week.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
 dict(to_email="info@exhibytesolution.com", company="Exhibyte Solution (GradSPro #1043)", category="job_application",
      subject="Front-End Developer Intern application - Saumya Patel (React/TypeScript)",
      body=f"""Hello,

Saw your Front-End Developer Intern opening in Surat. I'm writing because React and TypeScript are honestly my strongest suit, and I'd rather intern somewhere with real client work than keep building only for myself.

I'm Saumya Patel, Ahmedabad-based (happy to discuss the Surat on-site bit on a call - location practicalities included). My frontend work so far: a live website-review platform (stage.entrext.com), Shopify storefronts and landing pages for clients, and the UIs for several full-stack AI products. React, Next.js, TypeScript, modern CSS, component-driven - beyond the "fundamentals" listed, which is fine, I'll happily work at whatever level the team needs.

{LINKS}

Resume attached. Immediate joiner from my side.

Thanks,
Saumya Patel
+91 8866553976 | saumyavishwam@gmail.com
"""),
 dict(to_email="sai.dastane@kenexai.com", company="KenexAi (GradSPro #1069)", category="job_application",
      subject="Full Stack Developer application - Saumya Patel (Ahmedabad, AI products)",
      body=f"""Hi Sai,

Saw the Full Stack Developer position at KenexAi - React/Node/TypeScript, REST APIs, databases, and building something from the ground up in an AI company. That's a very close match to what I've been doing, so here goes.

I'm Saumya Patel, Ahmedabad-based. Recent work: building and deploying my own product STAGE (stage.entrext.com) end to end - frontend, APIs, deployment and supporting real users on it - plus an enterprise AI assistant with identity/clearance workflows, an email-enrichment platform and an AI interviewing agent. I'm comfortable owning a feature from UI to database, and I've had to learn the deployment/operations side simply because nobody else was there to do it.

{LINKS}

Resume attached. Happy to talk this week - a call, or a small task, whichever gives you a better read.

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
