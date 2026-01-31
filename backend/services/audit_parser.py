import re
from backend.services.pdf_extractor import extract_full_text


def parse_audit_questions(pdf_path: str) -> list[dict]:
    """Parse numbered audit questions from a DHCS Submission Review Form PDF."""
    text = extract_full_text(pdf_path)
    return parse_questions_from_text(text)


def parse_questions_from_text(text: str) -> list[dict]:
    """Extract structured questions from raw text."""
    text = re.sub(r'Rev\.\s*08/2023', '', text)

    # Match: number. Does ... (Reference: ...)
    # Use non-greedy .*? WITHOUT requiring ? before (Reference:)
    # because some questions have statement text after the ? mark
    pattern = r'(\d+)\.\s+(Does\b.*?)\s*\(Reference:\s*(.*?)\)'
    matches = re.findall(pattern, text, re.DOTALL)

    questions = []
    for match in matches:
        number = int(match[0])
        question_text = re.sub(r'\s+', ' ', match[1]).strip()
        reference = match[2].strip()
        questions.append({
            "question_number": number,
            "question_text": question_text,
            "reference": reference,
        })

    # Deduplicate by question number
    seen = set()
    unique = []
    for q in questions:
        if q["question_number"] not in seen:
            seen.add(q["question_number"])
            unique.append(q)

    return sorted(unique, key=lambda q: q["question_number"])
