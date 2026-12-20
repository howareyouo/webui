"""Prompt analysis: parse a prompt with the same parser used for generation,
report what the model will actually see, and propose a cleaner rewrite.

Everything here is deterministic and works without a loaded model or GPU.
Token counting uses the configured CLIP tokenizer when one is available and
falls back to a word-based estimate otherwise.
"""

import re

from modules import prompt_parser

MAX_TOKENS_PER_CHUNK = 75

# Filler phrases removed from the rewrite, with a concrete replacement when one
# exists. SD 1.x/2.x CLIP has no useful visual association for them, or they
# pull against photographic prompts.
DROP_PHRASES = [
    "8k raw", "8k", "4k", "raw", "lifelike texture", "unreal engine",
    "masterpiece", "best quality", "high resolution", "high quality",
    "ultra detailed", "extremely detailed", "highly detailed", "trending on artstation",
    "award winning",
]

REPLACEMENTS = {
    "masterpiece": "detailed",
    "high resolution": "sharp focus",
    "high quality": "sharp focus",
    "lifelike texture": "detailed skin texture",
    "unreal engine": "cinematic lighting",
}

# Style words that contradict each other if both appear in the same chunk.
CONTRADICTIONS = [
    ("photorealistic", "unreal engine"),
    ("photo-realistic", "unreal engine"),
    ("photorealistic", "anime"),
    ("photo-realistic", "cartoon"),
    ("photorealistic", "illustration"),
    ("photorealistic", "3d render"),
    ("photo", "unreal engine"),
]

# Multi-word concepts that should stay together when a long comma-less run is
# split into tags.
TAG_PHRASES = [
    "off shoulder", "off-shoulder", "long sleeve", "slim fitted", "slim-fit",
    "fitted tee", "casual blouse", "simple background", "black background",
    "void", "solid background", "plain background", "blunt bangs", "sharp focus",
    "detailed skin", "cinematic lighting", "unreal engine", "depth of field",
]

# Weight limits that are common in practice; outside this range is suspicious.
WEIGHT_MIN = 0.2
WEIGHT_MAX = 2.0

_TOKEN_RE = re.compile(r"""
    \\\(|\\\)|\\\[|\\\]|\\\\|\\|
    \(|\[|
    :\s*([+-]?[.\d]+)\s*\)|
    \)|]|
    [^\\()\[\]:]+|
    :
""", re.X)
_BREAK_RE = re.compile(r"\s*\bBREAK\b\s*", re.S)


def _word_regex(word):
    return re.compile(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])", re.I)


def _tokenize(text):
    """Count CLIP tokens for text, falling back to a word estimate."""
    try:
        from modules.sd_hijack import model_hijack
        if getattr(model_hijack, "clip", None) is not None:
            count, _ = model_hijack.get_prompt_lengths(text or "")
            if isinstance(count, int):
                return count
    except Exception:
        pass
    return len((text or "").split())


def _issue(level, message, snippet=""):
    return {"level": level, "message": message, "snippet": snippet}


class _Chunk:
    """One BREAK-separated section of a prompt, described as ordered items."""

    def __init__(self):
        self.items = []  # [{"text": str, "weight": float}]

    def text(self):
        return ", ".join(item["text"] for item in self.items)

    def add_text(self, text, weight):
        text = re.sub(r"\s+", " ", text).strip(" \n")
        if not text:
            return
        for part in re.split(r"[,\n]+", text):
            part = re.sub(r"\s+", " ", part).strip()
            if part:
                self.items.append({"text": part, "weight": weight})


def _scan(prompt):
    """Parse a prompt into BREAK-separated chunks of {text, weight} items.

    This mirrors the bracket/weight rules of modules.prompt_parser so the
    result reflects what the model actually receives: a weight applies to the
    whole text inside its brackets, and BREAK starts a new chunk.
    """
    chunks = []
    chunk = _Chunk()
    chunks.append(chunk)

    round_brackets = []  # stack of item-list start indexes
    square_brackets = []

    def apply_weight(start, multiplier):
        for item in chunk.items[start:]:
            item["weight"] *= multiplier

    def new_chunk():
        nonlocal chunk
        if chunk.items:
            chunk = _Chunk()
            chunks.append(chunk)

    for m in _TOKEN_RE.finditer(prompt):
        text = m.group(0)
        weight = m.group(1)

        if text.startswith("\\"):
            chunk.add_text(text[1:], 1.0)
        elif text == "(":
            round_brackets.append(len(chunk.items))
        elif text == "[":
            square_brackets.append(len(chunk.items))
        elif weight is not None and round_brackets:
            apply_weight(round_brackets.pop(), float(weight))
        elif text == ")" and round_brackets:
            apply_weight(round_brackets.pop(), 1.1)
        elif text == "]" and square_brackets:
            apply_weight(square_brackets.pop(), 1 / 1.1)
        else:
            parts = _BREAK_RE.split(text)
            for i, part in enumerate(parts):
                if i > 0:
                    new_chunk()
                chunk.add_text(part, 1.0)

    for start in round_brackets:
        apply_weight(start, 1.1)
    for start in square_brackets:
        apply_weight(start, 1 / 1.1)

    return [c for c in chunks if c.items]


def analyze_prompt(prompt):
    """How the prompt is parsed, what looks wrong, and a cleaner rewrite."""
    if not (prompt or "").strip():
        return {"empty": True, "issues": [], "chunks": [], "token_count": 0, "optimized": ""}

    issues = []
    chunk_infos = []
    chunks = _scan(prompt)

    for index, chunk in enumerate(chunks, 1):
        text = chunk.text()
        tokens = _tokenize(text)
        chunk_infos.append({"index": index, "text": text, "token_count": tokens})

        if tokens > MAX_TOKENS_PER_CHUNK:
            issues.append(_issue(
                "error",
                f"第 {index} 段有 {tokens} token，超过 {MAX_TOKENS_PER_CHUNK}，"
                f"超出部分会被截断（实际生效 {MAX_TOKENS_PER_CHUNK}）",
                text,
            ))

        # A weight attached to several comma-separated items boosts all of them.
        grouped = {}
        for item in chunk.items:
            grouped.setdefault(round(item["weight"], 4), []).append(item["text"])
        for weight, texts in grouped.items():
            if weight != 1.0 and len(texts) > 1:
                issues.append(_issue(
                    "info",
                    f"第 {index} 段：权重 {weight:g} 作用于 {len(texts)} 个词条（整组加强）；"
                    "只想加强其中一个时，需单独写成 (词:权重)",
                    " / ".join(texts)[:90],
                ))

        lower = text.lower()

        hit_fillers = _distinct_fillers(lower)
        if hit_fillers:
            issues.append(_issue(
                "info",
                "填充词 "
                + "、".join("“" + p + "”" for p in hit_fillers[:4])
                + " 对画面没有具体指向，可以删除或换成具体描述",
                ", ".join(hit_fillers),
            ))

        reported = []
        for a, b in CONTRADICTIONS:
            if a in lower and b in lower:
                if any(a in prev or prev in a for prev in reported):
                    continue
                reported.append(a)
                issues.append(_issue(
                    "warning",
                    f"风格描述互相矛盾：“{a}” 与 “{b}” 同时出现，注意力会在两者间摇摆",
                    f"{a} / {b}",
                ))

        for item in chunk.items:
            words = item["text"].split()
            if len(words) > 6:
                issues.append(_issue(
                    "warning",
                    f"第 {index} 段有一段 {len(words)} 个词的长短语，没有逗号分隔；"
                    "CLIP 会把它们混成一个概念，建议拆成逗号分隔的标签",
                    item["text"][:90],
                ))

        for weight in sorted(grouped):
            if weight < WEIGHT_MIN or weight > WEIGHT_MAX:
                issues.append(_issue(
                    "warning",
                    f"第 {index} 段权重 {weight:g} 超出常见范围（{WEIGHT_MIN:g}–{WEIGHT_MAX:g}），"
                    "容易让画面过拟合或压掉其它内容",
                    f":{weight:g}",
                ))

    if not issues:
        issues.append(_issue("ok", "没有发现明显的解析或权重问题"))

    return {
        "empty": False,
        "issues": issues,
        "chunks": chunk_infos,
        "token_count": _tokenize(prompt),
        "optimized": optimize_prompt(prompt),
    }


def _distinct_fillers(lower_text):
    """Filler phrases present in lower_text, without substring duplicates."""
    hits = []
    for phrase in DROP_PHRASES:
        m = _word_regex(phrase).search(lower_text)
        if m:
            hits.append((m.start(), phrase))
    hits.sort()
    result = []
    for _, phrase in hits:
        if not any(phrase == r or phrase in r.split() or r in phrase.split() for r in result):
            result.append(phrase)
    return result


def _split_long_item(text):
    """Break a long comma-less item into tag-sized pieces at known tags."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text.split()) <= 6:
        return [text]

    lower = text.lower()
    hits = []
    for phrase in TAG_PHRASES:
        for m in re.finditer(r"(?<![\w-])" + re.escape(phrase) + r"(?![\w-])", lower):
            hits.append((m.start(), m.end(), text[m.start():m.end()]))
    hits.sort(key=lambda h: (h[0], -(h[1] - h[0])))

    chosen = []
    for hit in hits:
        if chosen and hit[0] < chosen[-1][1]:
            continue
        chosen.append(hit)

    pieces = []
    pos = 0
    for start, end, piece in chosen:
        if start > pos:
            pieces.append(text[pos:start].strip())
        pieces.append(piece.strip())
        pos = end
    if pos < len(text):
        pieces.append(text[pos:].strip())
    return [p for p in pieces if p] or [text]


def _drop_fillers(text):
    """Remove filler phrases from a tag; return replacement text or ''."""
    original = text
    cleaned = text
    for phrase in sorted(DROP_PHRASES, key=len, reverse=True):
        cleaned = _word_regex(phrase).sub("", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,")
    if cleaned:
        return cleaned
    return REPLACEMENTS.get(original.lower(), "")


def optimize_prompt(prompt):
    """Deterministic rewrite: drop filler, split tag runs, normalize weights."""
    if not (prompt or "").strip():
        return ""

    out_chunks = []
    for chunk in _scan(prompt):
        entries = []  # (text, weight)
        for item in chunk.items:
            for piece in _split_long_item(item["text"]):
                cleaned = _drop_fillers(piece)
                if cleaned:
                    entries.append((cleaned, item["weight"]))

        if not entries:
            continue

        parts = []
        run = []
        run_weight = None
        for text, weight in entries:
            if run and abs(weight - run_weight) > 1e-6:
                parts.append(_format_run(run, run_weight))
                run = []
            if not run:
                run_weight = weight
            run.append(text)
        if run:
            parts.append(_format_run(run, run_weight))

        out_chunks.append(", ".join(parts))

    return "\nBREAK ".join(out_chunks)


def _format_run(run, weight):
    text = ", ".join(run)
    if abs(weight - 1.0) < 1e-6:
        return text
    return f"({text}:{weight:g})"
