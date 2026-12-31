import re
from io import BytesIO

import fitz
from docx import Document
from docx.opc.exceptions import PackageNotFoundError


KNOWN_SKILLS = (
    "python", "java", "javascript", "typescript", "react", "node.js", "sql",
    "fastapi", "django", "flask", "machine learning", "data analysis",
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "html", "css",
    "aws", "azure", "docker", "git", "excel", "power bi", "tableau",
)


def extract_text(filename: str, content: bytes) -> str:
    suffix = filename.lower().rsplit(".", 1)[-1]
    try:
        if suffix == "pdf":
            with fitz.open(stream=content, filetype="pdf") as document:
                return "\n".join(page.get_text() for page in document).strip()
        if suffix == "docx":
            document = Document(BytesIO(content))
            return "\n".join(paragraph.text for paragraph in document.paragraphs).strip()
    except (fitz.FileDataError, PackageNotFoundError) as error:
        raise ValueError("The uploaded document is invalid or unreadable.") from error
    raise ValueError("Only PDF and DOCX resumes are supported.")


def parse_resume(text: str) -> dict:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    email_match = re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text)
    skills_found = [
        skill for skill in KNOWN_SKILLS
        if re.search(rf"(?<![\w]){re.escape(skill)}(?![\w])", text, re.IGNORECASE)
    ]
    return {
        "name": lines[0][:120] if lines else "",
        "email": email_match.group(0) if email_match else "",
        "skills": skills_found,
        "education": [line for line in lines if re.search(
            r"\b(bachelor|master|b\.?tech|m\.?tech|degree|university|college|education)\b",
            line, re.IGNORECASE,
        )],
        "experience": [line for line in lines if re.search(
            r"\b(experience|engineer|developer|analyst|intern|years?)\b",
            line, re.IGNORECASE,
        )],
        "projects": [line for line in lines if re.search(
            r"\b(project|built|developed|implemented)\b", line, re.IGNORECASE,
        )],
        "certifications": [line for line in lines if re.search(
            r"\b(certification|certified|certificate)\b", line, re.IGNORECASE,
        )],
    }
