from __future__ import annotations
import re


def lint_response(question: str, answer: str, max_chars: int = 4000) -> dict:
    text = answer.strip()
    sentences = [s.strip() for s in re.split(r"(?<=[。！？.!?])\s*", text) if s.strip()]
    normalized = [re.sub(r"\W+", "", s.lower()) for s in sentences]
    duplicates = sorted({s for s in normalized if s and normalized.count(s) > 1})
    words = re.findall(r"[\w\u4e00-\u9fff]+", text.lower())
    repeated = sorted({w for w in words if len(w) >= 4 and words.count(w) >= 4})
    q_words = set(re.findall(r"[\w\u4e00-\u9fff]+", question.lower()))
    a_words = set(words)
    overlap = len(q_words & a_words) / max(1, len(q_words))
    issues = []
    if len(text) > max_chars: issues.append("回答过长")
    if duplicates: issues.append("存在重复句")
    if repeated: issues.append("存在高频重复词")
    if question.strip() and overlap < 0.15: issues.append("与问题的关键词重合度偏低")
    suggestions = []
    if len(text) > max_chars: suggestions.append("删去重复背景，先给结论，再保留必要依据。")
    if duplicates or repeated: suggestions.append("合并重复句或重复表达。")
    if overlap < 0.15 and question.strip(): suggestions.append("检查是否直接回答了用户的问题。")
    return {"char_count": len(text), "max_chars": max_chars, "keyword_overlap": round(overlap, 3),
            "duplicate_sentences": duplicates, "repeated_terms": repeated,
            "issues": issues, "suggestions": suggestions,
            "status": "needs_trim" if issues else "clean"}
