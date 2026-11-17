"""Product search: Persian-aware normalisation, word-by-word matching and relevance ranking.

Every product keeps two pre-normalised strings, rebuilt whenever it (or its brand/categories) changes:
  search_title  name + brand + SKU + the admin's related words   (strong matches)
  search_text   title + categories + descriptions + attributes   (everything searchable)

A query is normalised the same way and split into words. A product matches when EVERY word occurs somewhere in
search_text. Words are also compared with the spaces removed, so «تمیزکننده» finds «تمیز کننده» and vice versa.

Typo tolerance: a query word that appears nowhere in the catalogue is replaced by the closest catalogue word,
measured with a weighted Damerau-Levenshtein distance (see `edit_distance`). The caller is told about the
replacement so the visitor can insist on the original spelling (`fuzzy=False`).
"""

import html
import re
import time
import unicodedata
from collections import Counter

from django.db.models import Case, IntegerField, Q, TextField, Value, When
from django.db.models.functions import Replace
from django.utils.html import strip_tags

MAX_QUERY_LENGTH = 100
MAX_TOKENS = 8

_CHAR_MAP = str.maketrans(
    {
        "\u064a": "\u06cc", "\u0649": "\u06cc", "\u0626": "\u06cc", "\u06d0": "\u06cc",  # Arabic yeh forms, ئ -> Persian yeh
        "\u0643": "\u06a9", "\u06aa": "\u06a9",  # Arabic kaf -> Persian kaf
        "\u06c0": "\u0647", "\u06d5": "\u0647", "\u0629": "\u0647", "\u06c1": "\u0647", "\u06be": "\u0647",  # heh forms
        "\u0623": "\u0627", "\u0625": "\u0627", "\u0671": "\u0627", "\u0622": "\u0627",  # alef forms (آ, أ, إ, ٱ) -> ا
        "\u0624": "\u0648",  # ؤ -> و
        "\u200c": " ", "\u200d": "", "\u200e": "", "\u200f": "", "\u00a0": " ", "\u0640": "",  # ZWNJ, joiners, tatweel
        **{c: str(i) for i, c in enumerate("\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9")},  # Persian digits
        **{c: str(i) for i, c in enumerate("\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669")},  # Arabic-Indic digits
        "\u060c": " ", "\u061b": " ", "\u061f": " ", "\u066b": ".", "\u066c": "",
    }
)
_DIACRITICS = re.compile("[ً-ٰٟۖ-ۭ]")  # harakat, dagger alef, Quranic marks
_NON_WORD = re.compile(r"[^\w.]+", re.UNICODE)


def normalize(text) -> str:
    """Lower-case, unify Arabic/Persian letters and digits, drop diacritics/punctuation, collapse spaces."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", str(text)).translate(_CHAR_MAP)
    text = _DIACRITICS.sub("", text).lower()
    return " ".join(_NON_WORD.sub(" ", text).split())


def tokenize(query) -> list[str]:
    seen = []
    for token in normalize(str(query)[:MAX_QUERY_LENGTH]).split():
        if token not in seen:
            seen.append(token)
    return seen[:MAX_TOKENS]


def _plain(html_text) -> str:
    return html.unescape(strip_tags(html_text or ""))


def build_search_fields(product) -> tuple[str, str]:
    """(search_title, search_text) for a saved product."""
    title = normalize(" ".join([product.name, product.brand.name if product.brand_id else "", product.sku, product.search_keywords]))
    parts = [title]
    if product.pk:
        parts += [normalize(name) for name in product.categories.values_list("name", flat=True)]
    parts += [normalize(_plain(product.short_description)), normalize(_plain(product.description))]
    for item in product.attributes if isinstance(product.attributes, list) else []:
        if isinstance(item, dict):
            parts.append(normalize(f"{item.get('name', '')} {item.get('value', '')}"))
    return title, " ".join(p for p in parts if p)


def rebuild_search(products) -> None:
    """Recompute the search fields of the given products (a queryset or iterable) without touching other columns."""
    from .models import Product

    for product in products:
        title, text = build_search_fields(product)
        if (title, text) != (product.search_title, product.search_text):
            Product.objects.filter(pk=product.pk).update(search_title=title, search_text=text)
    invalidate_vocabulary()


def _squeezed(field):
    return Replace(field, Value(" ", output_field=TextField()), Value("", output_field=TextField()), output_field=TextField())


# ---------------------------------------------------------------- typo tolerance

# Substitution costs. A full mistake costs 1. Letters people mix up because they sound or look alike cost half,
# so «پولیس» (ش/س) is closer to «پولیش» than a random one-letter change is.
_SIMILAR_GROUPS = ("سصثش", "زذضظ", "تط", "قغ", "هح")
SIMILAR_COST = 0.5
_COSTS = {(a, b): SIMILAR_COST for group in _SIMILAR_GROUPS for a in group for b in group if a != b}


def _sub_cost(a: str, b: str) -> float:
    return 0 if a == b else _COSTS.get((a, b), 1)


def edit_distance(a: str, b: str, limit: float = 99) -> float:
    """Damerau-Levenshtein (adjacent swap = 1) with cheap substitution for similar-sounding letters.

    Returns a value > limit as soon as the distance is known to exceed it.
    """
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    previous2 = None
    previous = [float(j) for j in range(len(b) + 1)]
    for i in range(1, len(a) + 1):
        current = [float(i)] + [0.0] * len(b)
        for j in range(1, len(b) + 1):
            best = min(
                previous[j] + 1,  # deletion
                current[j - 1] + 1,  # insertion
                previous[j - 1] + _sub_cost(a[i - 1], b[j - 1]),
            )
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                best = min(best, previous2[j - 2] + 1)  # swapped neighbours
            current[j] = best
        if min(current) > limit:
            return limit + 1
        previous2, previous = previous, current
    return previous[-1]


def max_distance(word: str) -> float:
    """How many mistakes a word of this length may contain (short words are too ambiguous to guess)."""
    n = len(word)
    if n <= 3:
        return SIMILAR_COST
    return 1 if n <= 6 else 2


class _Vocabulary:
    """Every word of the active catalogue (title words count more) plus a cache of corrections already worked out."""

    def __init__(self, texts):
        self.counts = Counter()
        for title, text in texts:
            for word in title.split():
                self.counts[word] += 5
            for word in text.split():
                self.counts[word] += 1
        self.words = [w for w in self.counts if len(w) >= 3 and not any(c.isdigit() for c in w)]
        self.squeezed = "".join(self.counts)  # known = occurs inside a word or across a space (as the DB match does)
        self.spaced = " ".join(self.counts)
        self.corrections: dict[str, str | None] = {}
        self.built = time.monotonic()

    def knows(self, token: str) -> bool:
        return token in self.spaced or token in self.squeezed

    def correct(self, token: str) -> str | None:
        if token not in self.corrections:
            self.corrections[token] = self._closest(token)
        return self.corrections[token]

    def _closest(self, token: str) -> str | None:
        limit = max_distance(token)
        best, best_key = None, None
        for word in self.words:
            if abs(len(word) - len(token)) > limit:
                continue
            distance = edit_distance(token, word, limit)
            if distance > limit:
                continue
            key = (distance, -self.counts[word])  # closest first, then the most common word
            if best_key is None or key < best_key:
                best, best_key = word, key
        return best


_VOCAB_TTL = 120  # seconds; saves also clear it (a status flip through a bulk update is picked up by the TTL)
_vocabulary: _Vocabulary | None = None


def invalidate_vocabulary() -> None:
    global _vocabulary
    _vocabulary = None


def get_vocabulary() -> _Vocabulary:
    global _vocabulary
    if _vocabulary is None or time.monotonic() - _vocabulary.built > _VOCAB_TTL:
        from .models import Product

        rows = Product.objects.filter(status=Product.Status.ACTIVE).values_list("search_title", "search_text")
        _vocabulary = _Vocabulary(rows)
    return _vocabulary


def resolve_query(query, fuzzy: bool = True) -> tuple[list[str], str | None]:
    """(words to search for, corrected text or None).

    `corrected` is set only when a word was really mistyped. Words with digits are never guessed (SKUs, sizes).
    """
    tokens = tokenize(query)
    if not fuzzy or not tokens:
        return tokens, None
    vocab = get_vocabulary()
    resolved, mistyped = [], False
    for token in tokens:
        fixed = None
        if not vocab.knows(token) and not any(c.isdigit() for c in token):
            fixed = vocab.correct(token)
        if fixed is None:
            resolved.append(token)
            continue
        resolved.append(fixed)
        mistyped = mistyped or edit_distance(token, fixed) >= SIMILAR_COST
    resolved = list(dict.fromkeys(resolved))
    return resolved, " ".join(resolved) if mistyped else None


def apply_search(qs, query, tokens=None):
    """Filter qs to products matching every word and annotate `_score` (higher = more relevant).

    `tokens` come from resolve_query(); without them the query is used exactly as typed.
    """
    tokens = tokenize(query) if tokens is None else tokens
    if not tokens:
        return qs

    qs = qs.annotate(_title_sq=_squeezed("search_title"), _text_sq=_squeezed("search_text"))
    score = Value(0, output_field=IntegerField())
    for token in tokens:
        qs = qs.filter(Q(search_text__contains=token) | Q(_text_sq__contains=token))
        score = score + Case(
            When(Q(search_title__startswith=token) | Q(search_title__contains=f" {token}"), then=Value(12)),  # a word starts with it
            When(Q(search_title__contains=token) | Q(_title_sq__contains=token), then=Value(8)),  # inside the title
            default=Value(1),  # only in categories/descriptions
            output_field=IntegerField(),
        )

    phrase = " ".join(tokens)
    sku = str(query)[:MAX_QUERY_LENGTH].translate(_CHAR_MAP).strip()
    return qs.annotate(
        _score=score
        + Case(When(sku__iexact=sku, then=Value(200)), default=Value(0), output_field=IntegerField())
        + Case(When(search_title=phrase, then=Value(100)), default=Value(0), output_field=IntegerField())
        + Case(When(search_title__startswith=phrase, then=Value(40)), default=Value(0), output_field=IntegerField())
        + Case(When(search_title__contains=phrase, then=Value(25)), default=Value(0), output_field=IntegerField())
    )
