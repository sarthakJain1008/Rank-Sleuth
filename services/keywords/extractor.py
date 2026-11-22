"""Content-based keyword extraction from crawled page data."""
import re
from typing import List
from urllib.parse import urlparse


def _clean_text(text: str) -> str:
    """Remove extra whitespace and lowercase."""
    return re.sub(r"\s+", " ", text or "").strip().lower()


def _extract_ngrams(text: str, min_words: int = 2, max_words: int = 5) -> List[str]:
    """Extract word n-grams from text."""
    words = re.findall(r"\b[a-z][a-z\-']{1,}\b", _clean_text(text))
    ngrams = []
    for n in range(min_words, max_words + 1):
        for i in range(len(words) - n + 1):
            phrase = " ".join(words[i : i + n])
            ngrams.append(phrase)
    return ngrams


def _extract_url_segments(url: str) -> List[str]:
    """Extract meaningful path segments from a URL."""
    parsed = urlparse(url)
    path = parsed.path
    segments = [seg for seg in path.split("/") if seg and len(seg) > 2]
    cleaned = []
    for seg in segments:
        # Replace hyphens and underscores with spaces
        phrase = re.sub(r"[-_]+", " ", seg).lower().strip()
        phrase = re.sub(r"\.[a-z]{2,4}$", "", phrase)  # remove extensions
        if phrase and len(phrase.split()) >= 2:
            cleaned.append(phrase)
    return cleaned


# Common stop words to filter out low-quality phrases
STOP_WORDS = frozenset(
    [
        "the", "and", "for", "are", "but", "not", "you", "all", "can", "had",
        "her", "was", "one", "our", "out", "day", "get", "has", "him", "his",
        "how", "its", "may", "new", "now", "old", "see", "two", "who", "did",
        "this", "that", "with", "from", "they", "will", "have", "been", "were",
        "said", "each", "which", "their", "would", "about", "there", "could",
        "other", "into", "than", "then", "some", "also", "more", "when",
        "your", "what", "just", "over", "like",
    ]
)


def _is_quality_phrase(phrase: str) -> bool:
    """Filter out low-quality keyword phrases."""
    words = phrase.split()
    if len(words) < 2 or len(words) > 5:
        return False
    # Reject phrases where ALL words are stop words
    non_stop = [w for w in words if w not in STOP_WORDS]
    if not non_stop:
        return False
    # Reject very short phrases with mostly stop words
    if len(non_stop) == 1 and len(words) > 3:
        return False
    return True


def extract_keywords_from_page(page_data: dict) -> List[str]:
    """
    Extracts candidate keywords from crawled page content.

    Sources (in priority order):
    - page_title
    - meta_description
    - h1
    - h2_list (list of strings)
    - h3_list (list of strings)
    - url path segments

    Returns:
        Deduplicated list of candidate keyword phrases (2-5 words).
    """
    candidate_phrases: List[str] = []

    # Text sources weighted by SEO importance
    text_sources = [
        page_data.get("page_title", "") or "",
        page_data.get("meta_description", "") or "",
        page_data.get("h1", "") or "",
    ]

    h2_list = page_data.get("h2_list") or []
    h3_list = page_data.get("h3_list") or []
    if isinstance(h2_list, list):
        text_sources.extend(h2_list)
    if isinstance(h3_list, list):
        text_sources.extend(h3_list)

    for text in text_sources:
        if text:
            candidate_phrases.extend(_extract_ngrams(text))

    # URL segments
    url = page_data.get("url", "") or ""
    if url:
        candidate_phrases.extend(_extract_url_segments(url))

    # Deduplicate while preserving first-seen order and filter quality
    seen = set()
    result = []
    for phrase in candidate_phrases:
        phrase = phrase.strip()
        if phrase not in seen and _is_quality_phrase(phrase):
            seen.add(phrase)
            result.append(phrase)

    return result
