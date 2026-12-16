"""
backend/cv_parser.py — Document Text Extraction Module (.PDF, .DOCX, .TXT)
Uses `pypdf` for PDFs and `python-docx` for Word resumes on the Python backend.
"""

import io
from pypdf import PdfReader
from docx import Document

SAMPLE_CVS = {
    "aiml": """Aarav Verma
B.Tech in Computer Science & Engineering (Specialization: AI & ML)
Location: Bengaluru / Bhubaneswar, India | Email: aarav.verma@example.com

SUMMARY
Final-year B.Tech CSE (AI & ML) undergraduate with hands-on experience building deep learning pipelines, generative adversarial networks, and logic-driven intelligent systems. Seeking entry-level AI/ML Engineer or Software Developer roles in India.

TECHNICAL SKILLS
Languages: Python, C++, Java, SQL, Prolog, JavaScript
AI / ML Frameworks: PyTorch, TensorFlow, Scikit-Learn, Pandas, NumPy, HuggingFace Transformers
Concepts: Deep Learning, LSTMs & GRUs, GANs, Boltzmann Machines, Data Structures & Algorithms, REST APIs
Tools: Git, Linux, Docker, Kaggle, Jupyter

PROJECTS
1. Deep Sequence Modeling & GAN Stabilization
- Built LSTM/GRU time-series forecasting models and mitigated mode collapse in GAN training using Wasserstein loss.
- Achieved 91.4% validation accuracy across benchmark datasets on Kaggle.
2. Enterprise Knowledge Graph & Logic Engine
- Designed semantic network representations and automated inference rules using Prolog and Python.
3. Full-Stack Resume Screening Microservice
- Developed a FastAPI + React web tool to parse PDF resumes and score keyword alignment.""",
    "sde": """Ananya Sharma
Full-Stack Software Engineer | 2.5 Years Experience
Location: Bengaluru, India | Phone: +91-9876543210

EXPERIENCE
Software Development Engineer - I | FinStack Technologies, Bengaluru (2024 - Present)
- Engineered high-throughput UPI payment reconciliation microservices in Node.js, TypeScript, and PostgreSQL handling 18,000+ RPM.
- Reduced API p95 latency by 38% via Redis caching and database query indexing.
- Built responsive React + Redux merchant dashboards used by 40,000+ Indian SMBs.

SKILLS
Languages: JavaScript (ES6+), TypeScript, Java, Python, SQL
Backend & Cloud: Node.js, Express, Spring Boot, PostgreSQL, MongoDB, Redis, AWS (EC2, S3, Lambda), Docker, Kubernetes
Frontend: React, Next.js, HTML5, CSS3, Tailwind""",
}


def extract_text_from_upload(filename: str, file_bytes: bytes) -> str:
    lower_name = (filename or "").lower()

    if lower_name.endswith(".txt"):
        return file_bytes.decode("utf-8", errors="ignore").strip()

    if lower_name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(file_bytes))
        pages_text = [page.extract_text() or "" for page in reader.pages]
        extracted = "\n".join(pages_text).strip()
        if not extracted:
            raise ValueError("Could not extract readable text from this PDF (it may be a scanned image).")
        return extracted

    if lower_name.endswith(".docx"):
        doc = Document(io.BytesIO(file_bytes))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        extracted = "\n".join(paragraphs).strip()
        if not extracted:
            raise ValueError("The uploaded DOCX file appears to be empty.")
        return extracted

    raise ValueError("Unsupported file format. Please upload a .PDF, .DOCX, or .TXT file.")
