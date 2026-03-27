# 📄 AI Resume Studio

A professional-grade AI resume builder powered by **Groq LLMs** and **Streamlit**, featuring a 5-step prompt chain architecture, 6 expert personas, and ATS optimization.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-FF4B4B?logo=streamlit&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-SDK-orange)

---

## ✨ Features

### Prompt Chain Architecture (5 Steps)
| Step | Name | Purpose |
|------|------|---------|
| 1 | **Structure Input** | Parses raw user input into clean, structured JSON |
| 2 | **Keyword Optimize** | Analyzes job description & identifies keyword gaps |
| 3 | **Generate Resume** | Produces the full resume using persona + tone + context |
| 4 | **ATS Review** | Scores ATS compatibility, readability, and keyword density |
| 5 | **Cover Letter** | Generates a tailored cover letter (optional) |

### 6 Expert Personas
- 🎯 **ATS Optimizer** — Maximum keyword density, clean ATS-parseable structure
- ✍️ **Executive Writer** — Strategic narrative, leadership positioning
- 💻 **Tech Recruiter** — FAANG-optimized, XYZ bullet formula
- 🎨 **Creative Professional** — Personality-forward, portfolio-integrated
- 🎓 **Fresh Graduate** — Education-first, transferable skills emphasis
- 🌍 **Career Changer** — Functional format, transition narrative

### 8 Industry Templates
Software Engineering · Data Science/ML · Product Management · Marketing · Finance/Banking · Healthcare · Consulting · General

Each template includes curated keyword banks and recommended resume sections.

### Additional Highlights
- **5 Tone Modifiers** — Professional, Bold, Concise, Warm, Academic
- **ATS Scoring** — Visual score bars for ATS, readability, and keyword density
- **Anti-Hallucination** — The AI only uses data you provide; empty fields are omitted, never fabricated
- **Streaming Responses** — Real-time token-by-token resume generation
- **Cover Letter Generation** — Optional, tailored to your resume and target job
- **Export** — Download as Markdown or plain text
- **Debug Mode** — Inspect the full prompt chain output at each step
- **Premium Dark UI** — Gradient cards, animated score meters, polished layout

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| Frontend | Streamlit |
| LLM Provider | Groq (native SDK) |
| Default Model | `openai/gpt-oss-120b` |
| Language | Python 3.10+ |

---

## 📁 Project Structure

```
resume-streamlit-app/
├── app.py               # Main Streamlit application (all logic)
├── requirements.txt     # Python dependencies
└── README.md            # This file
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- A [Groq API key](https://console.groq.com/)

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd resume-streamlit-app

# Create a virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Running the App

```bash
streamlit run app.py
```

Open your browser at `http://localhost:8501`.

### Configuration

You can provide your Groq API key in two ways:
1. **Environment variable** — `export GROQ_API_KEY=your_key_here`
2. **Sidebar input** — Paste it directly in the app's sidebar

---

## 📖 Usage

1. **Enter your API key** in the sidebar
2. **Select a persona** — choose the writing expert that fits your needs
3. **Pick your industry** — enables targeted keyword optimization
4. **Choose a tone** — controls the writing style
5. **Fill in your details** — name, email, phone, experience, education, skills
6. *(Optional)* **Paste a job description** — enables keyword gap analysis
7. *(Optional)* **Toggle cover letter** — generates one alongside your resume
8. Click **🚀 Generate Professional Resume**
9. View results across three tabs:
   - **✏️ Build Resume** — Input form and streaming generation
   - **👁️ Preview & Export** — Final resume with download buttons
   - **📊 Analysis** — ATS scores, strengths, and improvement suggestions

---

## 📋 Available Models

| Model | Best For |
|-------|----------|
| `openai/gpt-oss-120b` | Highest quality (default) |
| `llama-3.1-70b-versatile` | Strong general-purpose |
| `llama3-8b-8192` | Fast, good for iteration |
| `gemma2-9b-it` | Lightweight alternative |
| `mixtral-8x7b-32768` | Long-context tasks |

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

## Contributing

Contributions are welcome! Please open an issue or submit a pull request for any enhancements or bug fixes.
