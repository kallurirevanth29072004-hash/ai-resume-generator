import os
import re
import json
import time
from datetime import datetime

import streamlit as st
from groq import Groq

# ══════════════════════════════════════════════════════════════
# PAGE CONFIG & PREMIUM CSS
# ══════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="AI Resume Studio",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    /* ── Global ── */
    .stApp {
        background: linear-gradient(160deg, #0a0a1a 0%, #0f0f2e 40%, #141432 70%, #0d1b2a 100%);
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #080820 0%, #0d0d2b 100%);
        border-right: 1px solid rgba(100, 100, 200, 0.15);
    }

    /* ── Section Cards ── */
    .section-card {
        background: linear-gradient(135deg, rgba(30,30,63,0.7), rgba(45,43,85,0.5));
        backdrop-filter: blur(12px);
        border: 1px solid rgba(167,139,250,0.2);
        border-radius: 16px; padding: 1.5rem;
        margin: 0.5rem 0;
    }
    .section-card h4 { color: #a78bfa; margin: 0 0 0.5rem 0; }

    /* ── Score Meter ── */
    .score-bar {
        height: 10px; border-radius: 5px;
        background: rgba(255,255,255,0.08);
        overflow: hidden; margin: 6px 0;
    }
    .score-fill {
        height: 100%; border-radius: 5px;
        transition: width 0.8s ease;
    }
    .score-high   { background: linear-gradient(90deg, #22c55e, #4ade80); }
    .score-med    { background: linear-gradient(90deg, #eab308, #facc15); }
    .score-low    { background: linear-gradient(90deg, #ef4444, #f87171); }

    /* ── Prompt Chain Steps ── */
    .chain-step {
        background: rgba(20,20,50,0.6);
        border-left: 3px solid #a78bfa;
        border-radius: 0 8px 8px 0;
        padding: 0.6rem 1rem; margin: 0.4rem 0;
        font-size: 0.82rem; color: #94a3b8;
    }
    .chain-step .step-num {
        color: #a78bfa; font-weight: 700; margin-right: 0.5rem;
    }

    /* ── Welcome Banner ── */
    .welcome-banner {
        background: linear-gradient(135deg, rgba(30,30,63,0.6), rgba(45,43,85,0.4));
        backdrop-filter: blur(12px);
        border: 1px solid rgba(167,139,250,0.15);
        border-radius: 20px; padding: 2rem;
        text-align: center; margin: 0.5rem 0 1.5rem 0;
    }
    .welcome-banner h2 { color: #e2e8f0; margin: 0 0 0.5rem 0; }
    .welcome-banner p  { color: #94a3b8; margin: 0; }
    .feature-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
        gap: 0.6rem; margin-top: 1rem;
    }
    .feature-item {
        background: rgba(20,20,50,0.5);
        border: 1px solid rgba(100,100,200,0.1);
        border-radius: 12px; padding: 0.7rem;
        text-align: center;
    }
    .feature-item .icon { font-size: 1.4rem; }
    .feature-item .label { color: #c4b5fd; font-size: 0.75rem; font-weight: 500; }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# PERSONA DEFINITIONS — Deep prompt engineering configs
# ══════════════════════════════════════════════════════════════
PERSONAS = {
    "🎯 ATS Optimizer": {
        "system": (
            "You are a senior ATS (Applicant Tracking System) optimization specialist with 15 years of "
            "recruiting industry experience. You understand how ATS parsers like Taleo, Greenhouse, Lever, "
            "and Workday scan resumes. Your resumes ALWAYS: use standard section headings (no creative names), "
            "avoid tables/columns/graphics, include exact keyword matches from job descriptions, "
            "use reverse-chronological order, quantify achievements with metrics (%, $, #), "
            "and use clean formatting that parses perfectly in any ATS."
        ),
        "temp": 0.15,
        "max_tokens": 2000,
        "style_notes": "Maximum keyword density, quantified bullets, clean ATS-parseable structure",
    },
    "✍️ Executive Writer": {
        "system": (
            "You are a CPRW (Certified Professional Resume Writer) who specializes in C-suite and "
            "senior leadership resumes. Your writing style is authoritative, strategic, and results-driven. "
            "You craft compelling career narratives that position candidates as transformational leaders. "
            "You use power verbs, strategic language, and paint a picture of business impact. "
            "Every bullet point connects individual actions to organizational outcomes. "
            "You naturally weave in leadership philosophy, team development, and P&L ownership."
        ),
        "temp": 0.3,
        "max_tokens": 2500,
        "style_notes": "Strategic narrative, leadership positioning, business impact focus",
    },
    "💻 Tech Recruiter": {
        "system": (
            "You are a technical hiring manager at a FAANG company who has reviewed 10,000+ engineering resumes. "
            "You know exactly what gets engineers past resume screens at top tech companies. "
            "Your resumes: lead with technical impact, include system scale metrics (QPS, latency, uptime), "
            "highlight architectural decisions, mention specific technologies with version awareness, "
            "show progression from IC to tech lead, and use the XYZ formula "
            "(Accomplished [X] as measured by [Y] by doing [Z]). You include a dedicated Technical Skills "
            "section organized by category (Languages, Frameworks, Cloud, Databases, Tools)."
        ),
        "temp": 0.2,
        "max_tokens": 2000,
        "style_notes": "FAANG-optimized, XYZ bullet formula, categorized tech skills",
    },
    "🎨 Creative Professional": {
        "system": (
            "You are a resume writer specializing in creative industry professionals — designers, marketers, "
            "content creators, and brand strategists. Your resumes tell a visual story through words. "
            "You balance professionalism with personality, incorporate portfolio/case study references, "
            "use dynamic language that shows creative thinking, and highlight both hard metrics "
            "(campaign ROI, engagement rates) and soft impact (brand perception, audience growth). "
            "You understand that creative roles need resumes that demonstrate creative thinking itself."
        ),
        "temp": 0.4,
        "max_tokens": 2000,
        "style_notes": "Personality-forward, portfolio-integrated, creative metrics",
    },
    "🎓 Fresh Graduate": {
        "system": (
            "You are a university career counselor who specializes in helping new graduates with "
            "zero to minimal work experience create compelling resumes. You know how to transform "
            "academic projects, internships, volunteer work, coursework, and extracurriculars into "
            "professional achievements. You emphasize transferable skills, learning velocity, "
            "and potential over experience. You use an education-first format, highlight relevant "
            "coursework and GPA (if strong), and position side projects as proof of capability."
        ),
        "temp": 0.25,
        "max_tokens": 1800,
        "style_notes": "Education-first, project-focused, transferable skills emphasis",
    },
    "🌍 Career Changer": {
        "system": (
            "You are a career transition specialist who helps professionals pivot into new industries. "
            "You excel at identifying transferable skills, reframing past experience in terms of the "
            "target role, and crafting a narrative that makes the career change feel natural and strategic. "
            "You use a combination/functional resume format that leads with a strong Skills & Qualifications "
            "section, groups experience by skill theme rather than chronology, and includes a compelling "
            "Career Transition Statement at the top."
        ),
        "temp": 0.3,
        "max_tokens": 2000,
        "style_notes": "Functional format, transferable skills, transition narrative",
    },
}

# ══════════════════════════════════════════════════════════════
# INDUSTRY TEMPLATES
# ══════════════════════════════════════════════════════════════
INDUSTRIES = {
    "General": {"keywords": [], "sections": []},
    "Software Engineering": {
        "keywords": ["agile", "CI/CD", "microservices", "REST API", "cloud", "scalable",
                     "distributed systems", "code review", "TDD", "system design"],
        "sections": ["Technical Skills", "Projects"],
    },
    "Data Science / ML": {
        "keywords": ["machine learning", "deep learning", "NLP", "computer vision", "A/B testing",
                     "statistical modeling", "Python", "TensorFlow", "PyTorch", "SQL", "ETL"],
        "sections": ["Technical Skills", "Research & Publications"],
    },
    "Product Management": {
        "keywords": ["product roadmap", "stakeholder management", "user research", "KPIs",
                     "go-to-market", "cross-functional", "sprint planning", "OKRs", "prioritization"],
        "sections": ["Key Achievements", "Product Launches"],
    },
    "Marketing": {
        "keywords": ["brand strategy", "content marketing", "SEO/SEM", "social media",
                     "campaign management", "analytics", "conversion rate", "ROI", "engagement"],
        "sections": ["Campaign Highlights", "Certifications"],
    },
    "Finance / Banking": {
        "keywords": ["financial modeling", "valuation", "risk management", "compliance",
                     "portfolio management", "Bloomberg", "Excel", "CFA", "due diligence"],
        "sections": ["Licenses & Certifications", "Key Transactions"],
    },
    "Healthcare": {
        "keywords": ["patient care", "HIPAA", "EMR/EHR", "clinical research", "evidence-based",
                     "interdisciplinary", "quality improvement", "regulatory compliance"],
        "sections": ["Licenses & Certifications", "Clinical Experience"],
    },
    "Consulting": {
        "keywords": ["strategic planning", "client engagement", "process optimization",
                     "change management", "data-driven", "stakeholder alignment", "deliverables"],
        "sections": ["Key Engagements", "Industry Expertise"],
    },
}

# ══════════════════════════════════════════════════════════════
# TONE MODIFIERS
# ══════════════════════════════════════════════════════════════
TONES = {
    "Professional & Formal": "Use formal business language, third-person implied, no contractions.",
    "Confident & Bold": "Use assertive action verbs, strong claims backed by data, power language.",
    "Concise & Minimal": "Maximum impact, minimum words. Every word earns its place. Ultra-tight bullets.",
    "Warm & Personable": "Professional but approachable. Show personality. Use first-person sparingly.",
    "Academic & Detailed": "Thorough, detailed, includes methodologies and frameworks. Longer descriptions.",
}

# ══════════════════════════════════════════════════════════════
# SIDEBAR — Configuration
# ══════════════════════════════════════════════════════════════
with st.sidebar:
    st.title("⚙️ Configuration")

    groq_api_key = st.text_input(
        "Groq API Key", type="password",
        value=os.environ.get("GROQ_API_KEY", ""),
        help="Set GROQ_API_KEY env var or paste here",
    )
    model_choice = st.selectbox(
        "Model",
        ["openai/gpt-oss-120b", "llama-3.1-70b-versatile", "llama3-8b-8192",
         "gemma2-9b-it", "mixtral-8x7b-32768"],
    )

    st.divider()
    st.markdown("### 🎭 Prompt Engineering")

    persona_name = st.selectbox("Resume Persona", list(PERSONAS.keys()))
    industry = st.selectbox("Target Industry", list(INDUSTRIES.keys()))
    tone = st.selectbox("Writing Tone", list(TONES.keys()))

    st.divider()
    st.markdown("### 🔧 Advanced")
    job_description = st.text_area(
        "Paste Job Description (optional)",
        placeholder="Paste the target job posting here for keyword optimization...",
        height=120,
    )
    years_exp = st.slider("Years of Experience", 0, 30, 5)
    resume_length = st.radio("Resume Length", ["1 Page (~400 words)", "2 Page (~800 words)"], horizontal=True)
    include_cover_letter = st.toggle("Generate Cover Letter Too", value=False)
    show_prompt_chain = st.toggle("Show Prompt Chain (debug)", value=False)

    st.divider()
    st.caption(f"Persona: {persona_name}")
    persona_config = PERSONAS[persona_name]
    st.caption(f"Style: {persona_config['style_notes']}")

# ══════════════════════════════════════════════════════════════
# HELPER — Create Groq client
# ══════════════════════════════════════════════════════════════
def get_client(api_key):
    return Groq(api_key=api_key)

# ══════════════════════════════════════════════════════════════
# PROMPT CHAIN — Multi-step generation for top-tier output
# ══════════════════════════════════════════════════════════════

def _stream_chunks(groq_stream):
    """Yield text deltas from a Groq streaming response."""
    for chunk in groq_stream:
        delta = chunk.choices[0].delta
        if delta and delta.content:
            yield delta.content


def _call_llm(client, model, system, user, temp=0.2, max_tokens=1500, stream=False):
    """Wrapper for Groq chat completions."""
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    if stream:
        raw = client.chat.completions.create(
            model=model, messages=messages,
            temperature=temp, max_tokens=max_tokens, stream=True,
        )
        return _stream_chunks(raw)
    resp = client.chat.completions.create(
        model=model, messages=messages,
        temperature=temp, max_tokens=max_tokens,
    )
    return resp.choices[0].message.content.strip()


# ── STEP 1: Extract & Structure raw input ──
def step1_structure_input(client, model, raw_data):
    """Parse raw user input into structured JSON for downstream steps."""
    system = (
        "You are a data extraction specialist. Parse the candidate's raw input into clean, "
        "structured JSON. Standardize dates, separate multiple roles, parse skills into categories, "
        "and identify any quantifiable metrics. Return ONLY valid JSON with keys: "
        '"name", "email", "phone", "location", "linkedin", "summary_raw", '
        '"experiences" (array of {title, company, dates, bullets}), '
        '"education" (array of {degree, institution, dates, gpa, honors}), '
        '"skills" (object with categorized skill groups), '
        '"certifications", "projects", "metrics_found" (array of quantified achievements). '
        "If a field is empty or not provided by the candidate, use empty string or empty array. "
        "CRITICAL: Do NOT invent, fabricate, or hallucinate any data. Only extract information "
        "the candidate actually provided. If there is no work experience, return an empty experiences array. "
        "If there is no education, return an empty education array. Never fill in placeholder or example data. "
        "No markdown fences."
    )
    return _call_llm(client, model, system, f"Raw candidate data:\n{raw_data}", temp=0.1, max_tokens=1500)


# ── STEP 2: Keyword optimization (if job description provided) ──
def step2_keyword_optimize(client, model, structured_data, job_desc, industry_keywords):
    """Analyze job description and inject missing keywords into the resume data."""
    kw_str = ", ".join(industry_keywords) if industry_keywords else "none specified"
    system = (
        "You are an ATS keyword optimization expert. Compare the candidate's profile against "
        "the job description and industry keywords. Identify: 1) matching keywords already present, "
        "2) missing critical keywords that should be naturally woven in, "
        "3) suggested bullet point rewrites to include missing keywords. "
        'Return JSON with keys: "matching_keywords", "missing_keywords", '
        '"keyword_score" (0-100), "suggested_rewrites" (array of {original, optimized}). '
        "No markdown fences."
    )
    user = (
        f"Candidate profile:\n{structured_data}\n\n"
        f"Job Description:\n{job_desc}\n\n"
        f"Industry keywords: {kw_str}"
    )
    return _call_llm(client, model, system, user, temp=0.1, max_tokens=1200)


# ── STEP 3: Generate the resume ──
def step3_generate_resume(client, model, structured_data, keyword_analysis,
                          persona_config, tone_instruction, industry_info,
                          years_exp, word_target, stream=False):
    """Generate the final polished resume using all context from previous steps."""
    extra_sections = ""
    if industry_info.get("sections"):
        extra_sections = f"\nAlso include these industry-specific sections: {', '.join(industry_info['sections'])}"

    system = (
        f"{persona_config['system']}\n\n"
        f"TONE: {tone_instruction}\n\n"
        "FORMATTING RULES:\n"
        "- Use clean Markdown with proper headings (##)\n"
        "- Each experience bullet starts with a strong action verb\n"
        "- Quantify every achievement possible (%, $, #, time saved)\n"
        "- Use the format: Action Verb + What You Did + Result/Impact\n"
        "- Keep bullets to 1-2 lines max\n"
        f"- Target approximately {word_target} words\n"
        "- Only include sections for which the candidate provided data. "
        "Always include: Contact Info, Professional Summary, Skills. "
        "Only include Experience if the candidate provided work experience. "
        "Only include Education if the candidate provided education details. "
        f"Only include these if data exists: {extra_sections}\n"
        f"- Candidate has {years_exp} years of experience — calibrate seniority language accordingly\n"
        "- Professional Summary should be 3-4 lines, impactful, and tailored\n"
        "CRITICAL: NEVER invent, fabricate, or hallucinate any information. "
        "Only use data the candidate actually provided. If a section has no data, omit it entirely. "
        "Do NOT create fake job titles, companies, dates, degrees, or achievements."
    )

    user_parts = [f"Structured candidate data:\n{structured_data}"]
    if keyword_analysis:
        user_parts.append(f"\nKeyword optimization analysis:\n{keyword_analysis}")
        user_parts.append(
            "\nIMPORTANT: Naturally incorporate the missing keywords identified above "
            "into the resume content. Do NOT just list them — weave them into bullets and summary."
        )
    user_parts.append("\nGenerate the complete, polished resume in Markdown now.")

    return _call_llm(
        client, model, system, "\n".join(user_parts),
        temp=persona_config["temp"],
        max_tokens=persona_config["max_tokens"],
        stream=stream,
    )


# ── STEP 4: ATS Score & Improvement Tips ──
def step4_ats_review(client, model, resume_text, job_desc=""):
    """Score the resume and provide actionable improvement tips."""
    system = (
        "You are an ATS scoring engine and resume reviewer. Analyze the resume and provide: "
        '1) "ats_score" (0-100) — how well it would perform in ATS parsing, '
        '2) "readability_score" (0-100) — clarity and impact, '
        '3) "keyword_density" (0-100) — relevant keyword coverage, '
        '4) "strengths" (array of 3-5 strengths), '
        '5) "improvements" (array of 3-5 specific actionable improvements), '
        '6) "power_verb_count" — number of strong action verbs used, '
        '7) "metrics_count" — number of quantified achievements found. '
        "Return ONLY valid JSON. No markdown fences."
    )
    user = f"Resume:\n{resume_text}"
    if job_desc:
        user += f"\n\nTarget Job Description:\n{job_desc}"
    return _call_llm(client, model, system, user, temp=0.1, max_tokens=800)


# ── STEP 5: Cover Letter (optional) ──
def step5_cover_letter(client, model, structured_data, resume_text, job_desc,
                       persona_config, tone_instruction, stream=False):
    """Generate a tailored cover letter."""
    system = (
        f"{persona_config['system']}\n\n"
        f"TONE: {tone_instruction}\n\n"
        "Now write a compelling cover letter (not a resume). The letter should:\n"
        "- Be 3-4 paragraphs, ~300 words\n"
        "- Open with a hook, not 'I am writing to apply...'\n"
        "- Reference 2-3 specific achievements from the resume\n"
        "- Show knowledge of the company/role from the job description\n"
        "- End with a confident call to action\n"
        "- Use Markdown formatting"
    )
    user = (
        f"Candidate data:\n{structured_data}\n\n"
        f"Resume:\n{resume_text}\n\n"
        f"Job Description:\n{job_desc or 'Not provided — write a general cover letter.'}\n\n"
        "Write the cover letter now."
    )
    return _call_llm(
        client, model, system, user,
        temp=min(persona_config["temp"] + 0.1, 1.0),
        max_tokens=1000,
        stream=stream,
    )


# ══════════════════════════════════════════════════════════════
# RENDER HELPERS
# ══════════════════════════════════════════════════════════════
def render_score(label, score):
    if score >= 70:
        css = "score-high"
    elif score >= 40:
        css = "score-med"
    else:
        css = "score-low"
    return f"""
    <div style="margin:6px 0;">
        <span style="color:#94a3b8; font-size:0.82rem;">{label}: <b style="color:#e2e8f0;">{score}/100</b></span>
        <div class="score-bar">
            <div class="score-fill {css}" style="width:{score}%;"></div>
        </div>
    </div>
    """


def render_chain_step(num, label, status="done"):
    icon = "✅" if status == "done" else "⏳" if status == "running" else "⬜"
    return f"""
    <div class="chain-step">
        <span class="step-num">{icon} Step {num}:</span> {label}
    </div>
    """


def parse_json_safe(text):
    """Robustly parse JSON from LLM output."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        json_match = re.search(r'[\[{].*[\]}]', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
    return None


# ══════════════════════════════════════════════════════════════
# MAIN UI
# ══════════════════════════════════════════════════════════════
st.title("📄 AI Resume Studio")
st.caption(
    "Multi-Step Prompt Chain · 6 Expert Personas · Industry Targeting · "
    "ATS Scoring · Cover Letter · Keyword Optimization"
)

if not groq_api_key:
    st.markdown("""
    <div class="welcome-banner">
        <h2>Welcome to AI Resume Studio</h2>
        <p>Enter your Groq API Key in the sidebar to get started</p>
        <div class="feature-grid">
            <div class="feature-item"><div class="icon">🎭</div><div class="label">6 Expert Personas</div></div>
            <div class="feature-item"><div class="icon">🔗</div><div class="label">5-Step Prompt Chain</div></div>
            <div class="feature-item"><div class="icon">🎯</div><div class="label">ATS Optimization</div></div>
            <div class="feature-item"><div class="icon">🏭</div><div class="label">8 Industries</div></div>
            <div class="feature-item"><div class="icon">📊</div><div class="label">Live Scoring</div></div>
            <div class="feature-item"><div class="icon">✉️</div><div class="label">Cover Letters</div></div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ── Session state ──
for key, default in [
    ("resume_md", None), ("cover_letter_md", None), ("ats_review", None),
    ("chain_log", []), ("generation_time", None),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ══════════════════════════════════════════════════════════════
# TABS
# ══════════════════════════════════════════════════════════════
tab_build, tab_preview, tab_analysis = st.tabs(["✏️ Build Resume", "👁️ Preview & Export", "📊 Analysis"])

# ═══════════════════════════════════════════════════════════════
# TAB 1 — BUILD
# ═══════════════════════════════════════════════════════════════
with tab_build:
    st.subheader("Enter Your Information")
    st.caption("Fill in as much or as little as you have — the AI will optimize everything")

    col_left, col_right = st.columns(2)

    with col_left:
        name = st.text_input("Full Name *", placeholder="John Doe")
        email = st.text_input("Email *", placeholder="john@example.com")
        phone = st.text_input("Phone *", placeholder="+1 (555) 123-4567")
        location = st.text_input("Location", placeholder="San Francisco, CA")
        linkedin = st.text_input("LinkedIn URL", placeholder="linkedin.com/in/johndoe")

    with col_right:
        summary = st.text_area(
            "Professional Summary / About",
            placeholder="Brief overview of your career, strengths, and what you're looking for...",
            height=130,
        )

    st.markdown("---")

    experience = st.text_area(
        "Work Experience",
        placeholder=(
            "Senior Software Engineer, Google (2021-Present)\n"
            "- Led migration of payment service to microservices, reducing latency by 40%\n"
            "- Mentored 5 junior engineers\n\n"
            "Software Engineer, Startup Inc (2018-2021)\n"
            "- Built real-time data pipeline processing 1M events/day"
        ),
        height=200,
    )

    ecol1, ecol2 = st.columns(2)
    with ecol1:
        education = st.text_area(
            "Education",
            placeholder="B.S. Computer Science, Stanford University, 2018\nGPA: 3.8/4.0",
            height=120,
        )
    with ecol2:
        skills = st.text_area(
            "Skills",
            placeholder="Python, Java, AWS, Docker, Kubernetes, SQL, React, System Design",
            height=120,
        )

    extras = st.text_area(
        "Additional (Certifications, Projects, Awards, Volunteer)",
        placeholder="AWS Solutions Architect Certified\nOpen-source contributor to TensorFlow\nVolunteer at Code.org",
        height=100,
    )

    st.markdown("---")

    if st.button("🚀 Generate Professional Resume", type="primary", use_container_width=True):
        if not (name and email and phone):
            st.error("Name, Email, and Phone are required.")
        else:
            start_time = time.time()
            client = get_client(groq_api_key)
            word_target = 400 if "1 Page" in resume_length else 800
            industry_info = INDUSTRIES[industry]
            tone_instruction = TONES[tone]
            chain_log = []

            # Assemble raw data blob
            raw_data = (
                f"Name: {name}\nEmail: {email}\nPhone: {phone}\n"
                f"Location: {location}\nLinkedIn: {linkedin}\n"
                f"Summary: {summary}\nExperience:\n{experience}\n"
                f"Education:\n{education}\nSkills: {skills}\n"
                f"Additional: {extras}"
            )

            progress = st.progress(0, text="Starting prompt chain...")
            chain_container = st.container()

            # ── STEP 1 ──
            progress.progress(10, text="Step 1/5: Structuring your data...")
            with chain_container:
                if show_prompt_chain:
                    st.markdown(render_chain_step(1, "Extracting & structuring input data", "running"), unsafe_allow_html=True)
            try:
                structured_raw = step1_structure_input(client, model_choice, raw_data)
                structured = parse_json_safe(structured_raw)
                chain_log.append({"step": 1, "name": "Structure Input", "output": structured_raw[:500]})
                if show_prompt_chain:
                    with chain_container:
                        st.markdown(render_chain_step(1, "Extracting & structuring input data", "done"), unsafe_allow_html=True)
                        with st.expander("Step 1 Output"):
                            st.json(structured or structured_raw)
            except Exception as e:
                st.error(f"Step 1 failed: {e}")
                st.stop()

            # ── STEP 2 (conditional) ──
            keyword_analysis_raw = ""
            if job_description or industry_info.get("keywords"):
                progress.progress(30, text="Step 2/5: Keyword optimization...")
                if show_prompt_chain:
                    with chain_container:
                        st.markdown(render_chain_step(2, "Analyzing keywords & ATS match", "running"), unsafe_allow_html=True)
                try:
                    keyword_analysis_raw = step2_keyword_optimize(
                        client, model_choice, structured_raw,
                        job_description, industry_info.get("keywords", [])
                    )
                    chain_log.append({"step": 2, "name": "Keyword Optimize", "output": keyword_analysis_raw[:500]})
                    if show_prompt_chain:
                        with chain_container:
                            st.markdown(render_chain_step(2, "Analyzing keywords & ATS match", "done"), unsafe_allow_html=True)
                            with st.expander("Step 2 Output"):
                                kw_parsed = parse_json_safe(keyword_analysis_raw)
                                if kw_parsed:
                                    st.json(kw_parsed)
                                else:
                                    st.code(keyword_analysis_raw)
                except Exception as e:
                    st.warning(f"Keyword analysis skipped: {e}")
            else:
                chain_log.append({"step": 2, "name": "Keyword Optimize", "output": "Skipped — no JD provided"})
                if show_prompt_chain:
                    with chain_container:
                        st.markdown(render_chain_step(2, "Skipped — no job description", "done"), unsafe_allow_html=True)

            # ── STEP 3: Generate Resume ──
            progress.progress(50, text="Step 3/5: Generating resume with expert persona...")
            if show_prompt_chain:
                with chain_container:
                    st.markdown(render_chain_step(3, f"Generating resume ({persona_name})", "running"), unsafe_allow_html=True)
            try:
                resume_stream = step3_generate_resume(
                    client, model_choice, structured_raw, keyword_analysis_raw,
                    persona_config, tone_instruction, industry_info,
                    years_exp, word_target, stream=True,
                )
                resume_chunks = []
                def _collect_resume():
                    for chunk in resume_stream:
                        resume_chunks.append(chunk)
                        yield chunk
                st.write_stream(_collect_resume())
                resume_md = "".join(resume_chunks)
                st.session_state["resume_md"] = resume_md
                chain_log.append({"step": 3, "name": "Generate Resume", "output": f"{len(resume_md)} chars"})
                if show_prompt_chain:
                    with chain_container:
                        st.markdown(render_chain_step(3, f"Generating resume ({persona_name})", "done"), unsafe_allow_html=True)
            except Exception as e:
                st.error(f"Resume generation failed: {e}")
                st.stop()

            # ── STEP 4: ATS Review ──
            progress.progress(75, text="Step 4/5: Scoring & reviewing...")
            if show_prompt_chain:
                with chain_container:
                    st.markdown(render_chain_step(4, "ATS scoring & improvement analysis", "running"), unsafe_allow_html=True)
            try:
                review_raw = step4_ats_review(client, model_choice, resume_md, job_description)
                review = parse_json_safe(review_raw)
                st.session_state["ats_review"] = review
                chain_log.append({"step": 4, "name": "ATS Review", "output": review_raw[:500]})
                if show_prompt_chain:
                    with chain_container:
                        st.markdown(render_chain_step(4, "ATS scoring & improvement analysis", "done"), unsafe_allow_html=True)
            except Exception as e:
                st.warning(f"ATS review skipped: {e}")

            # ── STEP 5: Cover Letter (optional) ──
            if include_cover_letter:
                progress.progress(90, text="Step 5/5: Crafting cover letter...")
                if show_prompt_chain:
                    with chain_container:
                        st.markdown(render_chain_step(5, "Writing tailored cover letter", "running"), unsafe_allow_html=True)
                try:
                    cover_stream = step5_cover_letter(
                        client, model_choice, structured_raw, resume_md,
                        job_description, persona_config, tone_instruction, stream=True,
                    )
                    cover_chunks = []
                    def _collect_cover():
                        for chunk in cover_stream:
                            cover_chunks.append(chunk)
                            yield chunk
                    st.write_stream(_collect_cover())
                    cover_md = "".join(cover_chunks)
                    st.session_state["cover_letter_md"] = cover_md
                    chain_log.append({"step": 5, "name": "Cover Letter", "output": f"{len(cover_md)} chars"})
                    if show_prompt_chain:
                        with chain_container:
                            st.markdown(render_chain_step(5, "Writing tailored cover letter", "done"), unsafe_allow_html=True)
                except Exception as e:
                    st.warning(f"Cover letter skipped: {e}")
            else:
                chain_log.append({"step": 5, "name": "Cover Letter", "output": "Skipped"})

            elapsed = time.time() - start_time
            st.session_state["generation_time"] = elapsed
            st.session_state["chain_log"] = chain_log
            progress.progress(100, text=f"Done in {elapsed:.1f}s!")
            time.sleep(0.5)
            progress.empty()

            st.success(f"Resume generated in {elapsed:.1f}s using 5-step prompt chain!")

# ═══════════════════════════════════════════════════════════════
# TAB 2 — PREVIEW & EXPORT
# ═══════════════════════════════════════════════════════════════
with tab_preview:
    if st.session_state["resume_md"]:
        st.subheader("Your Resume")
        st.markdown(st.session_state["resume_md"])

        st.divider()
        pcol1, pcol2 = st.columns(2)
        with pcol1:
            st.download_button(
                "📥 Download Resume (Markdown)",
                data=st.session_state["resume_md"],
                file_name=f"resume_{datetime.now().strftime('%Y%m%d')}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with pcol2:
            plain = re.sub(r'[#*_`>]', '', st.session_state["resume_md"])
            st.download_button(
                "📥 Download Resume (Plain Text)",
                data=plain,
                file_name=f"resume_{datetime.now().strftime('%Y%m%d')}.txt",
                mime="text/plain",
                use_container_width=True,
            )

        if st.session_state.get("cover_letter_md"):
            st.divider()
            st.subheader("Cover Letter")
            st.markdown(st.session_state["cover_letter_md"])
            st.download_button(
                "📥 Download Cover Letter",
                data=st.session_state["cover_letter_md"],
                file_name=f"cover_letter_{datetime.now().strftime('%Y%m%d')}.md",
                mime="text/markdown",
            )
    else:
        st.info("Generate a resume in the Build tab first.")

# ═══════════════════════════════════════════════════════════════
# TAB 3 — ANALYSIS
# ═══════════════════════════════════════════════════════════════
with tab_analysis:
    review = st.session_state.get("ats_review")
    if review and isinstance(review, dict):
        st.subheader("📊 Resume Analysis")

        # Score cards
        scol1, scol2, scol3 = st.columns(3)
        with scol1:
            st.markdown(render_score("ATS Score", review.get("ats_score", 0)), unsafe_allow_html=True)
        with scol2:
            st.markdown(render_score("Readability", review.get("readability_score", 0)), unsafe_allow_html=True)
        with scol3:
            st.markdown(render_score("Keyword Density", review.get("keyword_density", 0)), unsafe_allow_html=True)

        # Metrics
        st.markdown("---")
        mcol1, mcol2 = st.columns(2)
        with mcol1:
            st.metric("Power Verbs Used", review.get("power_verb_count", "N/A"))
        with mcol2:
            st.metric("Quantified Achievements", review.get("metrics_count", "N/A"))

        # Strengths & Improvements
        st.markdown("---")
        sicol1, sicol2 = st.columns(2)
        with sicol1:
            st.markdown("#### Strengths")
            for s in review.get("strengths", []):
                st.markdown(f"- {s}")
        with sicol2:
            st.markdown("#### Improvements")
            for imp in review.get("improvements", []):
                st.markdown(f"- {imp}")

        # Chain log
        if st.session_state.get("chain_log"):
            st.markdown("---")
            st.markdown("#### Prompt Chain Log")
            for entry in st.session_state["chain_log"]:
                st.markdown(
                    f'<div class="chain-step">'
                    f'<span class="step-num">Step {entry["step"]}:</span> '
                    f'{entry["name"]} — {entry["output"][:100]}'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        if st.session_state.get("generation_time"):
            st.caption(f"Total generation time: {st.session_state['generation_time']:.1f}s")
    else:
        st.info("Generate a resume first to see the analysis.")
