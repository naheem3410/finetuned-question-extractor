"""Tests for the cutter."""

from json_extractor.cutter.question_start import QuestionStartCutter

TEXT = "EXAM 2019 HEADER\n\n1. First question\nA. yes\n\n2. Second question\n\n3. Third question\n"


def _starts() -> list[int]:
    return [TEXT.index("1. First"), TEXT.index("2. Second"), TEXT.index("3. Third")]


def test_small_text_becomes_one_piece_with_the_header_as_context() -> None:
    """Everything fits in one piece, and the text before question 1 is the context."""
    pieces = QuestionStartCutter().cut(TEXT, _starts())
    assert len(pieces) == 1
    assert pieces[0].context == "EXAM 2019 HEADER"
    assert pieces[0].text.startswith("1. First question")
    assert pieces[0].text.endswith("3. Third question")


def test_pieces_are_cut_only_at_question_starts() -> None:
    """A small limit makes more pieces, but each begins with a question."""
    pieces = QuestionStartCutter(max_chars=30).cut(TEXT, _starts())
    assert len(pieces) == 3
    assert [p.text.split(".")[0] for p in pieces] == ["1", "2", "3"]
    assert [p.index for p in pieces] == [0, 1, 2]


def test_a_question_longer_than_the_limit_is_not_split() -> None:
    """One big question becomes one big piece."""
    text = "1. " + "word " * 100 + "\n2. Short\n"
    pieces = QuestionStartCutter(max_chars=50).cut(text, [0, text.index("2. Short")])
    assert len(pieces) == 2
    assert len(pieces[0].text) > 50


def test_context_is_limited_in_length() -> None:
    """Only the first context_chars characters of the header are kept."""
    text = "H" * 100 + "\n1. Q\n"
    pieces = QuestionStartCutter(context_chars=10).cut(text, [text.index("1. Q")])
    assert pieces[0].context == "H" * 10


def test_without_starts_the_text_is_cut_between_lines() -> None:
    """With no known question start the cut falls on line breaks."""
    text = "\n".join(f"line {n}" for n in range(20))
    pieces = QuestionStartCutter(max_chars=40).cut(text, [])
    assert len(pieces) > 1
    assert "\n".join(p.text for p in pieces) == text
    assert all(p.context == "" for p in pieces)


def test_empty_text_gives_no_pieces() -> None:
    """Blank input produces nothing."""
    assert QuestionStartCutter().cut("  \n ", []) == []


def test_invalid_and_duplicate_starts_are_ignored() -> None:
    """Out of range and repeated offsets do not create empty pieces."""
    pieces = QuestionStartCutter().cut("1. Q\n", [0, 0, 500, -1])
    assert len(pieces) == 1
