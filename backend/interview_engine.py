"""
backend/interview_engine.py — AI Interview Preparation & Answer Evaluation Engine
Generates fresh role-calibrated interview sets using Gemini at a uniform level
for all candidates, weighted toward:
  - 3 Short Answer Questions (SAQs)
  - 2 Hands-On Coding Problems (with Python starter code)
  - 1 Targeted MCQ
And evaluates candidate responses on the Python backend.
"""

import json
import os
from typing import Literal
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

UNIFORM_LEVEL = "Intermediate"
UNIFORM_TIER = "Standard"
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

class GeneratedQuestion(BaseModel):
    id: str = Field(description="Question ID like q1 through q6")
    type: Literal["SAQ", "CODING", "MCQ"]
    points: int = Field(description="10 for SAQ, 12 for CODING, 6 for MCQ")
    topic: str
    prompt: str
    starterCode: str | None = Field(
        default=None,
        description="Python starter code for CODING questions; null for SAQ and MCQ",
    )
    options: list[str] | None = Field(
        default=None,
        description="4 answer choices for MCQ questions; null for SAQ and CODING",
    )
    correctIndex: int | None = Field(
        default=None,
        description="0-based index (0-3) of the right option for MCQ; null otherwise",
    )
    expectedKeywords: list[str] = Field(
        default_factory=list,
        description="Key technical terms/concepts for SAQ and CODING evaluation",
    )
    modelAnswer: str


class InterviewSetPayload(BaseModel):
    questions: list[GeneratedQuestion]


def _build_prompt(role: str, skills: list[str]) -> str:
    skills_text = ", ".join(skills[:5]) if skills else "Python, SQL, Data Structures"
    return f"""
Generate a fresh technical interview set for a {role} candidate.
Relevant background skills: {skills_text}.

Rules:
1. Keep ALL questions strictly at the "{UNIFORM_LEVEL}" level and "{UNIFORM_TIER}" company bar so every candidate faces the same difficulty standard.
2. Return exactly 6 questions in this order:
   - q1, q2, q3: type "SAQ", points 10 each (30 points total)
   - q4, q5: type "CODING", points 12 each (24 points total), in Python with starterCode
   - q6: type "MCQ", points 6 (6 points total), with 4 options and correctIndex (0..3)
3. Avoid cliché/repeated templates; make each run produce fresh, practical questions suited to {role}.
""".strip()


def _fallback_questions(role: str, skills: list[str]) -> list[dict]:
    primary_skill = skills[0] if skills else "Python"
    return [
        {
            "id": "q1",
            "type": "SAQ",
            "points": 10,
            "topic": f"{role} Architecture",
            "prompt": f"How would you design a reliable, observable service for a {role} workflow using {primary_skill}?",
            "starterCode": None,
            "options": None,
            "correctIndex": None,
            "expectedKeywords": ["latency", "logging", "retry", "validation", "idempotency"],
            "modelAnswer": "Use input validation, structured logs, timeouts/retries with backoff, and health checks.",
        },
        {
            "id": "q2",
            "type": "SAQ",
            "points": 10,
            "topic": "Data & Indexing",
            "prompt": "When would you add a composite database index, and what trade-offs does it introduce on writes?",
            "starterCode": None,
            "options": None,
            "correctIndex": None,
            "expectedKeywords": ["index", "selectivity", "write", "query", "latency"],
            "modelAnswer": "Composite indexes speed up filtered/sorted reads matching the column prefix while adding write overhead.",
        },
        {
            "id": "q3",
            "type": "SAQ",
            "points": 10,
            "topic": "Debugging & Reliability",
            "prompt": "Walk through how you isolate a sudden spike in p95 response time in production.",
            "starterCode": None,
            "options": None,
            "correctIndex": None,
            "expectedKeywords": ["metrics", "logs", "bottleneck", "cache", "timeout"],
            "modelAnswer": "Check recent deploys, inspect error/latency metrics and traces, isolate slow queries or downstream calls, and mitigate.",
        },
        {
            "id": "q4",
            "type": "CODING",
            "points": 12,
            "topic": "Arrays & Hashing",
            "prompt": "Complete `top_k_frequent(nums, k)` to return the `k` most frequent integers in `nums`.",
            "starterCode": "def top_k_frequent(nums: list[int], k: int) -> list[int]:\n    # Write your solution here\n    pass\n",
            "options": None,
            "correctIndex": None,
            "expectedKeywords": ["Counter", "heap", "bucket", "dictionary", "O(n"],
            "modelAnswer": "Count frequencies with a hash map/Counter and select the top k elements via a heap or bucket sort.",
        },
        {
            "id": "q5",
            "type": "CODING",
            "points": 12,
            "topic": "String / Interval Processing",
            "prompt": "Complete `is_valid_parentheses(s)` to check if brackets `()`, `{}`, `[]` are balanced.",
            "starterCode": "def is_valid_parentheses(s: str) -> bool:\n    # Write your solution here\n    pass\n",
            "options": None,
            "correctIndex": None,
            "expectedKeywords": ["stack", "append", "pop", "O(n)", "mapping"],
            "modelAnswer": "Use a stack to push expected closing brackets and pop on matching closing characters.",
        },
        {
            "id": "q6",
            "type": "MCQ",
            "points": 6,
            "topic": "HTTP & APIs",
            "prompt": "Which HTTP status code best indicates that a client request is syntactically valid but cannot be processed due to semantic/validation rules?",
            "starterCode": None,
            "options": ["200 OK", "401 Unauthorized", "422 Unprocessable Entity", "503 Service Unavailable"],
            "correctIndex": 2,
            "expectedKeywords": ["422"],
            "modelAnswer": "422 Unprocessable Entity indicates well-formed syntax with invalid domain/semantic values.",
        },
    ]


def _normalize_questions(raw_questions: list[dict], role: str, skills: list[str]) -> list[dict]:
    specs = [
        ("q1", "SAQ", 10),
        ("q2", "SAQ", 10),
        ("q3", "SAQ", 10),
        ("q4", "CODING", 12),
        ("q5", "CODING", 12),
        ("q6", "MCQ", 6),
    ]
    fallback = _fallback_questions(role, skills)
    normalized: list[dict] = []

    for idx, (qid, qtype, pts) in enumerate(specs):
        item = raw_questions[idx] if idx < len(raw_questions) and isinstance(raw_questions[idx], dict) else {}
        fb = fallback[idx]
        prompt = (item.get("prompt") or "").strip() or fb["prompt"]
        topic = (item.get("topic") or "").strip() or fb["topic"]
        model_answer = (item.get("modelAnswer") or "").strip() or fb["modelAnswer"]
        keywords = item.get("expectedKeywords") if isinstance(item.get("expectedKeywords"), list) else fb["expectedKeywords"]

        if qtype == "CODING":
            starter = item.get("starterCode") or fb["starterCode"]
            options = None
            correct_idx = None
        elif qtype == "MCQ":
            starter = None
            opts = item.get("options")
            if not isinstance(opts, list) or len(opts) != 4:
                opts = fb["options"]
            options = [str(o) for o in opts]
            c_idx = item.get("correctIndex")
            correct_idx = c_idx if isinstance(c_idx, int) and 0 <= c_idx <= 3 else fb["correctIndex"]
        else:
            starter = None
            options = None
            correct_idx = None

        normalized.append(
            {
                "id": qid,
                "type": qtype,
                "points": pts,
                "topic": topic,
                "prompt": prompt,
                "starterCode": starter,
                "options": options,
                "correctIndex": correct_idx,
                "expectedKeywords": [str(k) for k in keywords],
                "modelAnswer": model_answer,
            }
        )

    return normalized


def generate_interview_questions(
    target_role: str,
    company_tier: str = UNIFORM_TIER,
    difficulty: str = UNIFORM_LEVEL,
    detected_skills: list[str] | None = None,
) -> dict:
    role = (target_role or "").strip() or "Software Development Engineer"
    skills = detected_skills or ["Python", "SQL", "Data Structures"]
    _ = (company_tier, difficulty)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    source_mode = "gemini"
    warning = None

    if not api_key:
        questions = _fallback_questions(role, skills)
        source_mode = "fallback"
        warning = "GEMINI_API_KEY not found in environment; loaded starter practice questions."
    else:
        try:
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model=model_name,
                contents=_build_prompt(role, skills),
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=InterviewSetPayload,
                    temperature=0.8,
                ),
            )
            raw_text = (response.text or "").strip()
            parsed = InterviewSetPayload.model_validate(json.loads(raw_text))
            questions = _normalize_questions([q.model_dump() for q in parsed.questions], role, skills)
        except Exception as exc:
            questions = _fallback_questions(role, skills)
            source_mode = "fallback"
            warning = f"Gemini generation fell back to starter questions ({exc})."

    return {
        "role": role,
        "companyTier": UNIFORM_TIER,
        "difficulty": UNIFORM_LEVEL,
        "totalPoints": sum(q["points"] for q in questions),
        "sourceMode": source_mode,
        "warning": warning,
        "questions": questions,
    }


def evaluate_answer(question: dict, user_response: str) -> dict:
    q_type = question.get("type")
    max_pts = question.get("points", 10)

    if q_type == "MCQ":
        try:
            selected = int(user_response)
        except (TypeError, ValueError):
            return {
                "earned": 0,
                "max": max_pts,
                "verdict": "Unanswered",
                "feedback": f"No option selected. {question.get('modelAnswer', '')}",
            }

        is_correct = selected == question.get("correctIndex")
        return {
            "earned": max_pts if is_correct else 0,
            "max": max_pts,
            "verdict": "Correct" if is_correct else "Incorrect",
            "feedback": (
                ("Spot on! " if is_correct else "Incorrect choice. ")
                + question.get("modelAnswer", "")
            ),
        }

    text = (user_response or "").strip()
    if len(text) < 15:
        return {
            "earned": 0,
            "max": max_pts,
            "verdict": "Incomplete Response",
            "feedback": "Response is too brief to score. Review the reference solution below.",
        }

    lower = text.lower()
    expected = question.get("expectedKeywords") or []
    matched = [kw for kw in expected if kw.lower() in lower]
    ratio = len(matched) / max(1, min(len(expected), 5))
    length_bonus = 0.15 if len(text) > 130 else 0.0
    earned = round(min(1.0, ratio * 0.85 + length_bonus) * max_pts)

    if earned >= max_pts * 0.8:
        verdict = "Strong Interview Answer"
    elif earned >= max_pts * 0.5:
        verdict = "Good Foundation"
    else:
        verdict = "Needs More Depth"

    return {
        "earned": earned,
        "max": max_pts,
        "verdict": verdict,
        "feedback": (
            f"Detected {len(matched)} key technical concepts "
            f"({', '.join(matched) if matched else 'none matched'}). "
            "Compare your solution against the reference below."
        ),
    }
