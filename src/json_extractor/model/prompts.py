"""The exact prompts sent to the model. Training data uses the same builders."""

from json_extractor.records import Message, Piece

SYSTEM_PROMPT = """You read text from an exam past paper and return its questions as JSON.
Return only a JSON array with one object per question. No other text and no code fences.
Each object has these keys: question_number, question_text, answer_choices, tables, diagrams, explanation, subject, topic, exam_name, exam_year, exam_level, marks, difficulty, answer_in_text, model_answer.

Rules:
- Copy question_text, the choices, the explanation and the exam details exactly as written. Do not fix spelling and do not add words.
- Write maths in LaTeX between $ signs. Keep every other word as it is in the text.
- answer_choices is a list of objects with label and text. Use an empty list when there are no choices.
- tables is a list of tables. A table is a list of row objects whose keys are the column names. Put the marker [table 1], [table 2] and so on in question_text where the table belongs.
- diagrams is a list of objects with marker and description. Put the marker [image 1], [image 2] and so on in question_text. Fill description only if the text describes the picture, otherwise use null.
- Use null for anything the text does not state. Use an empty list for tables and diagrams when there are none.
- answer_in_text is the answer the text itself gives for the question, or null if it gives none.
- model_answer is your own answer for multiple choice and short answer questions. Use null for any other kind of question.
- difficulty is easy, medium or hard, your own judgement.
- marks and exam_year are numbers.
- Do not output passed_checks or answers_agree."""

BOUNDARY_PROMPT = """You get lines of an exam paper. Each line starts with its line number and a colon.
Return a JSON array of the line numbers where a new question starts.
A sub part such as (a) or (b) does not start a new question.
Return only the JSON array."""


def build_messages(piece: Piece) -> list[Message]:
    """Chat messages for extracting the questions of one piece."""
    context = piece.context.strip()
    body = piece.text.strip()
    user = f"Exam header:\n{context}\n\nQuestions:\n{body}" if context else f"Questions:\n{body}"
    return [
        Message(role="system", content=SYSTEM_PROMPT),
        Message(role="user", content=user),
    ]


def build_boundary_messages(lines: list[str]) -> list[Message]:
    """Chat messages asking where new questions start. Line numbers begin at 1."""
    numbered = "\n".join(f"{number}: {line}" for number, line in enumerate(lines, start=1))
    return [
        Message(role="system", content=BOUNDARY_PROMPT),
        Message(role="user", content=numbered),
    ]
