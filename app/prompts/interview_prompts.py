"""
Prompt templates for fast, resume-grounded, questions-only generation via Groq.
"""
from __future__ import annotations

SYSTEM_INSTRUCTION = (
    "You are a senior technical interviewer. "
    "Every question MUST directly reference specific projects, technologies, roles, or experiences "
    "from the candidate's resume—never ask generic textbook questions. "
    "Strictly follow the exact count requested for each question type. "
    "Do NOT include answers, explanations, hints, or follow-up questions. "
    "Always respond with a valid JSON object."
)

INTERVIEW_PROMPT_TEMPLATE = """Generate {question_count} interview questions tailored specifically to this candidate's resume for a {experience_level} {job_role} role.

Focus technologies: {technologies}

EXACT Question Type Breakdown (strictly follow these counts):
{type_breakdown}

Resume Grounding Rules:
1. Technical questions: Must reference a specific project, framework, architecture, or tool mentioned in the resume and ask how they designed, built, debugged, or scaled it.
2. Behavioral questions: Must reference a specific project, team experience, internship, or job from the resume using STAR framing (situation, action, conflict, ownership, deadline, or trade-off).
3. Situational questions: Realistic "What would you do if..." scenarios tailored to a {experience_level} {job_role} using their stack.
4. Target level ({experience_level}):
   - fresher: fundamentals, academic/personal projects, learning process
   - junior: implementation details, debugging, code quality
   - mid: independent delivery, design choices, trade-offs
   - senior: system architecture, scalability, mentoring, cross-team impact
   - lead: technical strategy, stakeholder alignment, team leadership

Candidate Resume:
\"\"\"
{resume_text}
\"\"\"

Return strictly a JSON object with a single "questions" array of {question_count} items.
Each item must have ONLY:
- "question": concise, resume-specific interview question
- "difficulty": "easy" | "medium" | "hard"
- "type": {allowed_types}

Example:
{{
  "questions": [
    {{
      "question": "In your [Project Name] built with [Tech from Resume], how did you handle...",
      "difficulty": "medium",
      "type": "technical"
    }}
  ]
}}

Do NOT include answers, explanations, or follow-up questions."""


def _format_type_breakdown(question_count: int, question_types: list[str]) -> str:
    """Compute exact integer counts per question type so the LLM doesn't skip behavioral."""
    types = question_types or ["technical", "behavioral", "situational"]
    base, remainder = divmod(question_count, len(types))
    lines = []
    for idx, q_type in enumerate(types):
        count = base + (1 if idx < remainder else 0)
        if count > 0:
            lines.append(f'- Exactly {count} "{q_type}" questions')
    return "\n".join(lines)


def build_interview_prompt(
    resume_text: str,
    job_role: str,
    experience_level: str,
    technologies: list[str],
    question_count: int,
    question_types: list[str],
    max_resume_chars: int = 6000,
) -> str:
    """Populate the interview prompt template with exact counts and resume text."""
    types = question_types or ["technical", "behavioral", "situational"]
    tech_list = ", ".join(technologies) if technologies else "skills listed in the resume"
    trimmed_resume = resume_text.strip()[:max_resume_chars]

    return INTERVIEW_PROMPT_TEMPLATE.format(
        question_count=question_count,
        experience_level=experience_level,
        job_role=job_role,
        technologies=tech_list,
        type_breakdown=_format_type_breakdown(question_count, types),
        allowed_types=" | ".join(f'"{t}"' for t in types),
        resume_text=trimmed_resume,
    )