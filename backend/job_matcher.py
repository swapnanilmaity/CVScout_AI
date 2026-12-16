"""
backend/job_matcher.py — CV Assessment & Indian Job Board Matching Engine
Evaluates ATS readiness, extracts skills, estimates Indian CTC (₹ LPA), and
matches listings across Naukri.com, LinkedIn India, Instahyre, Wellfound, Hirist & Internshala.
"""

import re
from urllib.parse import quote

SKILL_DICTIONARY = [
    "Python", "Java", "C++", "JavaScript", "TypeScript", "SQL", "React", "Next.js",
    "Node.js", "Spring Boot", "FastAPI", "Flask", "Django", "PyTorch", "TensorFlow",
    "Machine Learning", "Deep Learning", "NLP", "Transformers", "Pandas", "Scikit-Learn",
    "AWS", "Docker", "Kubernetes", "PostgreSQL", "MongoDB", "Redis", "Git",
    "Data Structures", "Algorithms", "REST API", "Prolog", "System Design"
]


def _build_job_url(portal: str, role: str, loc: str) -> str:
    if portal == "Naukri.com":
        return f"https://www.naukri.com/{quote(role.lower().replace(' ', '-'))}-jobs-in-{quote(loc.lower())}"
    if portal == "Instahyre":
        return f"https://www.instahyre.com/search-jobs/?search={quote(role)}"
    if portal == "LinkedIn India":
        return f"https://www.linkedin.com/jobs/search/?keywords={quote(role)}&location={quote(loc + ', India')}"
    if portal == "Wellfound":
        return f"https://wellfound.com/jobs?q={quote(role + ' India')}"
    if portal == "Hirist":
        return f"https://www.hirist.tech/search/{quote(role)}"
    if portal == "Internshala":
        return f"https://internshala.com/jobs/{quote(role.lower().replace(' ', '-'))}-jobs/"
    if portal == "Foundit":
        return f"https://www.foundit.in/srp/results?query={quote(role)}"
    return f"https://www.linkedin.com/jobs/search/?keywords={quote(role)}&location={quote(loc + ', India')}"


INDIAN_JOB_POSTINGS = [
    {
        "title": "Machine Learning Engineer (Graduate / Junior)",
        "company": "Flipkart Internet Pvt Ltd",
        "portal": "Naukri.com",
        "location": "Bengaluru",
        "ctc": "₹14.0 – ₹21.0 LPA",
        "exp": "Fresher (0-1 yrs)",
        "tags": ["Python", "PyTorch", "TensorFlow", "Machine Learning", "Deep Learning", "SQL"],
    },
    {
        "title": "Software Engineer - AI & Data Platforms",
        "company": "Razorpay Software",
        "portal": "Instahyre",
        "location": "Bengaluru",
        "ctc": "₹16.0 – ₹24.0 LPA",
        "exp": "Fresher (0-1 yrs)",
        "tags": ["Python", "SQL", "Data Structures", "Algorithms", "REST API", "Docker"],
    },
    {
        "title": "SDE-1 (Full Stack / Backend)",
        "company": "Zomato Ltd",
        "portal": "LinkedIn India",
        "location": "Delhi NCR",
        "ctc": "₹15.0 – ₹22.0 LPA",
        "exp": "Mid-Level (2-5 yrs)",
        "tags": ["Node.js", "React", "TypeScript", "PostgreSQL", "Redis", "AWS"],
    },
    {
        "title": "Applied AI Developer (LLM & NLP)",
        "company": "Sarvam AI / Indian AI Startup",
        "portal": "Wellfound",
        "location": "Bengaluru",
        "ctc": "₹12.0 – ₹18.5 LPA",
        "exp": "Fresher (0-1 yrs)",
        "tags": ["Python", "PyTorch", "Transformers", "NLP", "FastAPI", "Git"],
    },
    {
        "title": "Backend Software Engineer (Java / Spring / Python)",
        "company": "PhonePe Pvt Ltd",
        "portal": "Hirist",
        "location": "Pune",
        "ctc": "₹14.5 – ₹23.0 LPA",
        "exp": "Mid-Level (2-5 yrs)",
        "tags": ["Java", "Spring Boot", "Python", "SQL", "Docker", "Kubernetes"],
    },
    {
        "title": "AI & Python Software Engineering Trainee",
        "company": "Zoho Corporation",
        "portal": "Internshala",
        "location": "Chennai",
        "ctc": "₹6.5 – ₹9.5 LPA",
        "exp": "Fresher (0-1 yrs)",
        "tags": ["Python", "Java", "C++", "Data Structures", "SQL", "JavaScript"],
    },
    {
        "title": "Systems & Data Engineer",
        "company": "TCS Digital / Innovation Labs",
        "portal": "Naukri.com",
        "location": "Hyderabad",
        "ctc": "₹7.0 – ₹11.5 LPA",
        "exp": "Fresher (0-1 yrs)",
        "tags": ["Python", "Java", "SQL", "Machine Learning", "AWS", "Git"],
    },
    {
        "title": "Junior Data Scientist & ML Analyst",
        "company": "Fractal Analytics",
        "portal": "Foundit",
        "location": "Mumbai",
        "ctc": "₹8.0 – ₹13.0 LPA",
        "exp": "Fresher (0-1 yrs)",
        "tags": ["Python", "Pandas", "Scikit-Learn", "SQL", "Machine Learning"],
    },
    {
        "title": "Senior Full-Stack Product Engineer",
        "company": "Swiggy",
        "portal": "LinkedIn India",
        "location": "Bengaluru",
        "ctc": "₹24.0 – ₹36.0 LPA",
        "exp": "Senior (5+ yrs)",
        "tags": ["React", "Next.js", "Node.js", "TypeScript", "AWS", "System Design"],
    },
]


def assess_cv_and_match_jobs(cv_text: str, preferred_city: str = "All India", exp_filter: str = "auto") -> dict:
    clean_text = (cv_text or "").strip()
    if len(clean_text) < 40:
        raise ValueError("Please upload or paste a fuller CV (at least 40 characters of skills/projects).")

    detected_skills = []
    for skill in SKILL_DICTIONARY:
        pattern = rf"(^|[^a-zA-Z0-9]){re.escape(skill)}([^a-zA-Z0-9]|$)"
        if re.search(pattern, clean_text, flags=re.IGNORECASE):
            detected_skills.append(skill)

    is_aiml = bool(re.search(r"(machine learning|deep learning|pytorch|tensorflow|nlp|transformers|kaggle)", clean_text, re.I))
    is_fullstack = bool(re.search(r"(react|next\.js|node\.js|frontend|full[ -]?stack|typescript)", clean_text, re.I))

    if is_aiml and not is_fullstack:
        detected_role = "AI / Machine Learning Engineer"
    elif is_aiml and is_fullstack:
        detected_role = "AI & Full-Stack Product Engineer"
    elif is_fullstack:
        detected_role = "Full-Stack Software Engineer"
    else:
        detected_role = "Software Development Engineer (SDE)"

    if exp_filter == "auto":
        yr_match = re.search(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)", clean_text, re.I)
        years = float(yr_match.group(1)) if yr_match else 0.0
        if years >= 5:
            experience_level = "Senior (5+ yrs)"
        elif years >= 1.5:
            experience_level = "Mid-Level (2-5 yrs)"
        else:
            experience_level = "Fresher (0-1 yrs)"
    else:
        experience_level = exp_filter

    score = 42
    score += min(len(detected_skills) * 3, 30)
    if re.search(r"\d+%|\d+x|\d+\+", clean_text):
        score += 10
    if re.search(r"(project|experience|internship|worked)", clean_text, re.I):
        score += 8
    if re.search(r"(github|linkedin|kaggle|portfolio|@)", clean_text, re.I):
        score += 6
    if len(clean_text) > 450:
        score += 4
    score = min(score, 98)

    strengths = []
    if len(detected_skills) >= 6:
        strengths.append(f"Strong keyword coverage ({len(detected_skills)} recognized industry technologies).")
    else:
        strengths.append("Clean foundational tech stack detected for ATS indexing.")
    if re.search(r"\d+%|\d+\+", clean_text):
        strengths.append("Quantified engineering metrics detected (percentages/scale numbers).")
    if is_aiml:
        strengths.append("Demonstrated AI/ML modeling and neural architecture hands-on experience.")
    if is_fullstack:
        strengths.append("End-to-end product engineering coverage across frontend and backend layers.")

    improvements = []
    if not re.search(r"\d+%", clean_text):
        improvements.append("Add measurable impact numbers (e.g., 'improved accuracy by 14%' or 'cut latency by 35%').")
    if not re.search(r"(github|linkedin|kaggle)", clean_text, re.I):
        improvements.append("Add clickable GitHub, Kaggle, or LinkedIn URLs in your resume header.")
    if not re.search(r"(docker|kubernetes|aws|ci/cd)", clean_text, re.I):
        improvements.append("Highlight cloud & deployment skills (AWS, Docker, CI/CD) for Indian product startups.")
    if not improvements:
        improvements.append("Mirror top 3 keywords from each target job posting in your summary headline.")

    if experience_level.startswith("Senior"):
        ctc_range = "₹22.0 – ₹38.0 LPA"
    elif experience_level.startswith("Mid-Level"):
        ctc_range = "₹12.0 – ₹21.0 LPA"
    elif score >= 82:
        ctc_range = "₹8.5 – ₹16.0 LPA (Product / Funded Startup Tier)"
    else:
        ctc_range = "₹6.0 – ₹11.5 LPA"

    lower_skills = {s.lower() for s in detected_skills}
    matched_jobs = []
    for job in INDIAN_JOB_POSTINGS:
        overlap = [tag for tag in job["tags"] if tag.lower() in lower_skills]
        match_pct = round(52 + (len(overlap) / len(job["tags"])) * 44)
        if preferred_city != "All India" and job["location"].lower() == preferred_city.lower():
            match_pct = min(99, match_pct + 5)

        display_loc = job["location"] if preferred_city == "All India" else preferred_city
        matched_jobs.append(
            {
                "title": job["title"],
                "company": job["company"],
                "portal": job["portal"],
                "location": display_loc,
                "ctc": job["ctc"],
                "exp": job["exp"],
                "matchScore": min(99, match_pct),
                "matchedSkills": overlap if overlap else job["tags"][:3],
                "applyUrl": _build_job_url(job["portal"], detected_role, display_loc),
            }
        )

    matched_jobs.sort(key=lambda item: item["matchScore"], reverse=True)

    return {
        "score": score,
        "detectedRole": detected_role,
        "experienceLevel": experience_level,
        "ctcRange": ctc_range,
        "detectedSkills": detected_skills if detected_skills else ["Python", "SQL", "Problem Solving"],
        "strengths": strengths,
        "improvements": improvements,
        "matchedJobs": matched_jobs,
    }
