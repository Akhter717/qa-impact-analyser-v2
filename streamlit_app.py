import streamlit as st
import requests
import json
from datetime import datetime

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="QA Impact Analyser",
    page_icon="🔍",
    layout="wide"
)

# ── CSS ────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.hero {
    background: linear-gradient(135deg, #1a1f2e 0%, #0d1b2a 100%);
    border: 1px solid #1e3a5f; border-radius: 12px;
    padding: 2rem 2.5rem; margin-bottom: 2rem;
}
.hero h1 { color: #e2e8f0; font-size: 1.9rem; margin: 0 0 0.3rem 0; }
.hero p  { color: #64748b; font-size: 0.93rem; margin: 0; }
.badge {
    display: inline-block; background: #0e2a47; color: #38bdf8;
    border: 1px solid #1e4d7b; border-radius: 20px;
    padding: 3px 12px; font-size: 0.72rem; font-weight: 600;
    margin: 0 4px 10px 0;
}
.card {
    background: #1a1f2e; border: 1px solid #2d3748;
    border-radius: 10px; padding: 1.4rem; margin-bottom: 1rem;
}
.lbl {
    font-size: 0.68rem; font-weight: 700; letter-spacing: 0.12em;
    text-transform: uppercase; color: #475569; margin-bottom: 0.4rem;
}
.chip {
    display: inline-block; padding: 4px 12px; border-radius: 20px;
    font-size: 0.8rem; font-weight: 600; margin: 3px;
}
.green  { background:#052e16; color:#4ade80; border:1px solid #166534; }
.orange { background:#2d1b00; color:#fb923c; border:1px solid #92400e; }
.blue   { background:#0d1b2a; color:#38bdf8; border:1px solid #1e4d7b; }
.red    { background:#2d0a0a; color:#f87171; border:1px solid #7f1d1d; }

.mrow   { display:flex; gap:1rem; margin-bottom:1.5rem; flex-wrap:wrap; }
.mbox   {
    flex:1; min-width:120px; background:#1a1f2e;
    border:1px solid #2d3748; border-radius:10px;
    padding:1.2rem; text-align:center;
}
.mnum  { font-size:1.8rem; font-weight:700; margin-bottom:4px; }
.mlbl  { font-size:0.72rem; color:#64748b; text-transform:uppercase; letter-spacing:0.08em; }

.report-header {
    background: #0d1b2a; border: 1px solid #1e3a5f;
    border-radius: 10px; padding: 1rem 1.5rem; margin-bottom: 1.5rem;
    display: flex; justify-content: space-between; align-items: center;
    flex-wrap: wrap; gap: 0.5rem;
}
.report-meta { color: #64748b; font-size: 0.82rem; }
.report-meta span { color: #38bdf8; font-weight: 600; }

.progress-step {
    display: flex; align-items: center; gap: 0.75rem;
    padding: 0.6rem 1rem; border-radius: 8px;
    margin-bottom: 0.4rem; font-size: 0.88rem;
}
.step-done { background: #052e16; color: #4ade80; border: 1px solid #166534; }
.step-running { background: #0d1b2a; color: #38bdf8; border: 1px solid #1e4d7b; }
.step-wait { background: #1a1f2e; color: #475569; border: 1px solid #2d3748; }

.stButton > button {
    background: linear-gradient(135deg,#1e40af,#1d4ed8) !important;
    color:white !important; border:none !important; border-radius:8px !important;
    padding:0.65rem 2rem !important; font-weight:600 !important; width:100% !important;
}
.download-btn {
    background: #0e2a47; color: #38bdf8; border: 1px solid #1e4d7b;
    border-radius: 8px; padding: 0.5rem 1.2rem; font-weight: 600;
    font-size: 0.85rem; cursor: pointer; text-decoration: none;
    display: inline-block; margin-top: 0.5rem;
}
</style>
""", unsafe_allow_html=True)


# ── Helpers ────────────────────────────────────────────────────────────────────
def fetch_java_files(owner: str, repo: str, path: str, token: str) -> list:
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }
    # Use root if path is "." or empty
    if path.strip() in [".", ""]:
        url = f"https://api.github.com/repos/{owner}/{repo}/contents"
    else:
        url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"

    files = []
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        items = resp.json()

        if isinstance(items, dict) and items.get("message"):
            st.error(f"GitHub API: {items['message']}")
            return files

        for item in items:
            if item["type"] == "file" and item["name"].endswith(".java"):
                r = requests.get(item["download_url"], headers=headers, timeout=15)
                files.append({
                    "name": item["name"],
                    "path": item["path"],
                    "content": r.text
                })
            elif item["type"] == "dir":
                files.extend(fetch_java_files(owner, repo, item["path"], token))

    except requests.exceptions.HTTPError as e:
        st.error(f"GitHub HTTP error: {e}")
    except requests.exceptions.ConnectionError:
        st.error("Could not connect to GitHub.")
    except requests.exceptions.Timeout:
        st.error("GitHub request timed out.")
    except Exception as e:
        st.error(f"Unexpected error: {e}")

    return files


def call_groq(groq_api_key: str, prompt: str) -> str:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {groq_api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
        "max_tokens": 2500
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=60)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def run_analysis(java_files: list, feature_desc: str, groq_key: str) -> dict:
    existing_context = ""
    for f in java_files:
        existing_context += f"\n\n=== {f['name']} ===\n{f['content']}"

    prompt = f"""You are a senior QA automation engineer specialising in Selenium TestNG.

Analyse these existing Java TestNG test files and the new feature described below.
Return ONLY a raw JSON object — no markdown fences, no explanation, no extra text.

EXISTING TEST FILES:
{existing_context}

NEW FEATURE TO TEST:
{feature_desc}

Return this exact JSON structure:
{{
  "summary": "one clear sentence summarising the impact",
  "existing_coverage": ["test method or area already covered", "..."],
  "coverage_gaps": ["specific gap in existing tests related to new feature", "..."],
  "new_scenarios": ["specific new test scenario needed", "..."],
  "risk_level": "Low or Medium or High",
  "risk_reason": "one sentence explaining risk",
  "recommendation": "EXTEND or ADD_NEW or REPLACE",
  "recommendation_reason": "one sentence explaining recommendation",
  "test_methods_found": ["list every @Test method name found across all files"],
  "files_analysed": ["list each filename analysed"],
  "generated_test_code": "Complete Java TestNG class implementing the new scenarios. Use proper @Test annotations, meaningful test method names, Assert statements, BeforeMethod/AfterMethod setup. Write real Selenium code matching the SauceDemo website patterns. Use \\n for newlines."
}}"""

    raw = call_groq(groq_key, prompt)
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()
    return json.loads(raw)


def build_text_report(result: dict, owner: str, repo: str, feature_desc: str, timestamp: str) -> str:
    """Build a plain text version of the full report for download."""
    lines = [
        "=" * 60,
        "QA IMPACT ANALYSIS REPORT",
        "=" * 60,
        f"Repository  : {owner}/{repo}",
        f"Analysed at : {timestamp}",
        f"Feature     : {feature_desc[:100]}...",
        "",
        "SUMMARY",
        "-" * 40,
        result.get("summary", ""),
        "",
        "RISK LEVEL",
        "-" * 40,
        f"{result.get('risk_level', '')} — {result.get('risk_reason', '')}",
        "",
        "RECOMMENDATION",
        "-" * 40,
        f"{result.get('recommendation', '')} — {result.get('recommendation_reason', '')}",
        "",
        "FILES ANALYSED",
        "-" * 40,
    ]
    for f in result.get("files_analysed", []):
        lines.append(f"  • {f}")

    lines += ["", "TEST METHODS FOUND", "-" * 40]
    for m in result.get("test_methods_found", []):
        lines.append(f"  • {m}")

    lines += ["", "EXISTING COVERAGE", "-" * 40]
    for c in result.get("existing_coverage", []):
        lines.append(f"  ✓ {c}")

    lines += ["", "COVERAGE GAPS", "-" * 40]
    for g in result.get("coverage_gaps", []):
        lines.append(f"  ⚠ {g}")

    lines += ["", "NEW SCENARIOS NEEDED", "-" * 40]
    for s in result.get("new_scenarios", []):
        lines.append(f"  → {s}")

    code = result.get("generated_test_code", "").replace("\\n", "\n").replace("\\t", "    ")
    lines += ["", "GENERATED TEST CODE", "-" * 40, code, "", "=" * 60]
    return "\n".join(lines)


# ── Hero ───────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <div style="margin-bottom:12px;">
        <span class="badge">AI-Powered</span>
        <span class="badge">GitHub MCP</span>
        <span class="badge">Groq · Llama 3.3 70B</span>
        <span class="badge">SauceDemo Ready</span>
    </div>
    <h1>🔍 QA Impact Analyser</h1>
    <p>Connect your GitHub repo → Describe a new feature → Instant AI-powered impact analysis on your existing test suite</p>
</div>
""", unsafe_allow_html=True)

with st.expander("ℹ️ How it works", expanded=False):
    st.markdown("""
    | Step | What happens |
    |---|---|
    | **1. GitHub MCP** | App calls GitHub REST API and fetches all `.java` test files from your repo |
    | **2. AI Agent** | Groq (Llama 3.3 70B) reads every test method and understands current coverage |
    | **3. Impact Analysis** | AI compares existing tests vs new feature — finds gaps, assesses risk |
    | **4. Code Generation** | AI generates a complete new TestNG class with real Selenium code |
    | **5. Report** | Full report displayed + downloadable as `.txt` file |
    
    **Demo repo:** `saucedemo.com` — Login, Products, Cart tests already uploaded.  
    **Try feature:** *"Checkout flow — user fills shipping info, selects payment, completes order"*
    """)

# ── Inputs ─────────────────────────────────────────────────────────────────────
col1, col2 = st.columns([1, 1], gap="large")

with col1:
    st.markdown("#### 🔗 GitHub Repository")
    github_owner = st.text_input("GitHub Username / Org", placeholder="e.g. Akhter717")
    github_repo  = st.text_input("Repository Name",       placeholder="e.g. qa-impact-analyser")
    github_path  = st.text_input("Test Folder Path",      value=".",
                                  help="Use '.' for root, or 'src/test/java/tests' for subfolder")

    st.markdown("#### 🔑 API Keys")
    groq_key     = st.secrets.get("GROQ_API_KEY",  "") if hasattr(st, "secrets") else ""
    github_token = st.secrets.get("GITHUB_TOKEN",  "") if hasattr(st, "secrets") else ""

    if not groq_key:
        groq_key = st.text_input("Groq API Key", type="password", placeholder="gsk_...")
    else:
        st.success("✅ Groq API Key loaded from Secrets")

    if not github_token:
        github_token = st.text_input("GitHub Personal Access Token", type="password", placeholder="ghp_...")
    else:
        st.success("✅ GitHub Token loaded from Secrets")

with col2:
    st.markdown("#### 📝 New Feature to Test")
    st.caption("💡 Try: *Checkout flow — user fills shipping info, selects payment method, completes order*")
    feature_desc = st.text_area(
        "Describe the feature",
        height=200,
        placeholder=(
            "Example:\n\n"
            "Checkout flow:\n"
            "- User adds item to cart\n"
            "- Clicks Checkout\n"
            "- Fills in First Name, Last Name, Zip Code\n"
            "- Clicks Continue\n"
            "- Reviews order summary\n"
            "- Clicks Finish\n"
            "- Sees order confirmation message"
        ),
        label_visibility="collapsed"
    )
    run_btn = st.button("🚀 Run Impact Analysis")

# ── Run ────────────────────────────────────────────────────────────────────────
if run_btn:
    errors = []
    if not github_owner.strip(): errors.append("GitHub username is required.")
    if not github_repo.strip():  errors.append("Repository name is required.")
    if not feature_desc.strip(): errors.append("Feature description is required.")
    if not groq_key:             errors.append("Groq API key is required.")
    if not github_token:         errors.append("GitHub token is required.")

    if errors:
        for e in errors:
            st.error(e)
        st.stop()

    timestamp = datetime.now().strftime("%d %b %Y, %I:%M %p")

    # ── Progress Steps UI ──────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### ⚙️ Running Analysis")

    step1 = st.empty()
    step2 = st.empty()
    step3 = st.empty()
    step4 = st.empty()

    def show_step(placeholder, icon, text, style):
        placeholder.markdown(
            f'<div class="progress-step {style}">{icon} {text}</div>',
            unsafe_allow_html=True
        )

    show_step(step1, "🔄", "Connecting to GitHub...", "step-running")
    show_step(step2, "⏳", "Waiting to fetch files...", "step-wait")
    show_step(step3, "⏳", "Waiting for AI analysis...", "step-wait")
    show_step(step4, "⏳", "Waiting to generate code...", "step-wait")

    # Step 1 — GitHub fetch
    java_files = fetch_java_files(
        github_owner.strip(), github_repo.strip(), github_path.strip(), github_token
    )

    if not java_files:
        show_step(step1, "❌", "GitHub connection failed — no Java files found", "step-running")
        st.error("No .java files found. Check repo name, path, and token.")
        st.stop()

    show_step(step1, "✅", f"Connected to GitHub — {len(java_files)} Java file(s) fetched from `{github_owner}/{github_repo}`", "step-done")
    show_step(step2, "🔄", f"Reading {len(java_files)} test file(s)...", "step-running")

    # Show fetched files & code
    with st.expander(f"📁 Files fetched from GitHub ({len(java_files)} files) — click to inspect", expanded=False):
        for f in java_files:
            st.markdown(f"**`{f['path']}`**")
            st.code(f["content"], language="java")

    show_step(step2, "✅", f"Read {len(java_files)} test file(s) — code loaded successfully", "step-done")
    show_step(step3, "🔄", "AI Agent analysing coverage and gaps... (15–30 sec)", "step-running")

    # Step 2 — AI analysis
    try:
        result = run_analysis(java_files, feature_desc, groq_key)
    except json.JSONDecodeError as e:
        show_step(step3, "❌", "AI returned unexpected format. Try again.", "step-running")
        st.error(f"JSON parse error: {e}")
        st.stop()
    except requests.exceptions.HTTPError as e:
        show_step(step3, "❌", f"Groq API error: {e}", "step-running")
        st.stop()
    except Exception as e:
        show_step(step3, "❌", f"Analysis failed: {e}", "step-running")
        st.stop()

    show_step(step3, "✅", "AI analysis complete — gaps and risks identified", "step-done")
    show_step(step4, "✅", "New test code generated successfully", "step-done")

    # ── Report Header ──────────────────────────────────────────────────────────
    st.markdown("---")
    risk = result.get("risk_level", "Medium")
    rec  = result.get("recommendation", "ADD_NEW")
    risk_color = {"Low": "#4ade80", "Medium": "#fb923c", "High": "#f87171"}.get(risk, "#fb923c")

    st.markdown(f"""
    <div class="report-header">
        <div>
            <div style="color:#e2e8f0;font-weight:700;font-size:1.1rem;">📊 Impact Analysis Report</div>
            <div class="report-meta">
                Repo: <span>{github_owner}/{github_repo}</span> &nbsp;|&nbsp;
                Files: <span>{len(java_files)}</span> &nbsp;|&nbsp;
                Analysed: <span>{timestamp}</span>
            </div>
        </div>
        <div style="color:{risk_color};font-weight:700;font-size:1rem;">
            Risk: {risk} &nbsp;|&nbsp; Action: {rec}
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Summary
    st.markdown(f"""
    <div class="card">
        <div class="lbl">AI Summary</div>
        <p style="color:#e2e8f0;margin:0;font-size:1rem;">{result.get("summary","")}</p>
    </div>""", unsafe_allow_html=True)

    # Metrics
    covered = len(result.get("existing_coverage", []))
    gaps    = len(result.get("coverage_gaps", []))
    new_sc  = len(result.get("new_scenarios", []))
    methods = len(result.get("test_methods_found", []))

    st.markdown(f"""
    <div class="mrow">
        <div class="mbox"><div class="mnum" style="color:#38bdf8">{methods}</div><div class="mlbl">Tests Found</div></div>
        <div class="mbox"><div class="mnum" style="color:#4ade80">{covered}</div><div class="mlbl">Areas Covered</div></div>
        <div class="mbox"><div class="mnum" style="color:#fb923c">{gaps}</div><div class="mlbl">Gaps Found</div></div>
        <div class="mbox"><div class="mnum" style="color:#a78bfa">{new_sc}</div><div class="mlbl">New Scenarios</div></div>
        <div class="mbox"><div class="mnum" style="color:{risk_color};font-size:1.3rem;">{risk}</div><div class="mlbl">Risk Level</div></div>
    </div>""", unsafe_allow_html=True)

    # Test methods found
    if result.get("test_methods_found"):
        with st.expander(f"🔬 Test methods found across all files ({methods} methods)", expanded=False):
            cols = st.columns(3)
            for i, method in enumerate(result.get("test_methods_found", [])):
                cols[i % 3].markdown(f'<span class="chip blue">⚡ {method}</span>', unsafe_allow_html=True)

    # Main tabs
    t1, t2, t3, t4, t5 = st.tabs([
        "✅ Existing Coverage",
        "⚠️ Gaps",
        "🆕 New Scenarios",
        "💻 Generated Code",
        "⬇️ Download Report"
    ])

    with t1:
        st.markdown("**What your current tests already cover:**")
        chips = " ".join(
            f'<span class="chip green">✓ {i}</span>'
            for i in result.get("existing_coverage", [])
        )
        st.markdown(chips or "_Nothing found._", unsafe_allow_html=True)

    with t2:
        st.markdown("**Gaps in your existing test suite for this feature:**")
        chips = " ".join(
            f'<span class="chip orange">⚠ {i}</span>'
            for i in result.get("coverage_gaps", [])
        )
        st.markdown(chips or "_No gaps found._", unsafe_allow_html=True)
        st.markdown(f"""
        <div class="card" style="margin-top:1rem;">
            <div class="lbl">Risk Assessment</div>
            <span class="chip {'green' if risk=='Low' else 'orange' if risk=='Medium' else 'red'}">{risk} Risk</span>
            <p style="color:#94a3b8;margin-top:0.6rem;font-size:0.9rem;">{result.get("risk_reason","")}</p>
        </div>""", unsafe_allow_html=True)

    with t3:
        st.markdown("**New test scenarios the AI recommends adding:**")
        chips = " ".join(
            f'<span class="chip blue">→ {i}</span>'
            for i in result.get("new_scenarios", [])
        )
        st.markdown(chips or "_No new scenarios._", unsafe_allow_html=True)
        rec_color = {"EXTEND": "#4ade80", "REPLACE": "#f87171", "ADD_NEW": "#a78bfa"}.get(rec, "#a78bfa")
        st.markdown(f"""
        <div class="card" style="margin-top:1rem;">
            <div class="lbl">Recommendation</div>
            <p style="color:{rec_color};font-weight:700;font-size:1.1rem;margin-bottom:4px;">{rec}</p>
            <p style="color:#94a3b8;font-size:0.9rem;margin:0;">{result.get("recommendation_reason","")}</p>
        </div>""", unsafe_allow_html=True)

    with t4:
        st.markdown("**Complete Java TestNG class generated by AI:**")
        code = result.get("generated_test_code", "// No code generated")
        code = code.replace("\\n", "\n").replace("\\t", "    ")
        st.code(code, language="java")
        st.download_button(
            label="⬇️ Download GeneratedTest.java",
            data=code,
            file_name="GeneratedTest.java",
            mime="text/plain",
            use_container_width=True
        )

    with t5:
        st.markdown("**Download the full analysis report as a text file:**")
        report_text = build_text_report(result, github_owner, github_repo, feature_desc, timestamp)
        st.code(report_text[:800] + "\n\n... (download for full report)", language=None)
        st.download_button(
            label="⬇️ Download Full Report (.txt)",
            data=report_text,
            file_name=f"qa_impact_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
            mime="text/plain",
            use_container_width=True
        )
