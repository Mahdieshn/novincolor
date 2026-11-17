"""Product search: Persian-aware normalisation, word-by-word matching and relevance ranking.

Every product keeps two pre-normalised strings, rebuilt whenever it (or its brand/categories) changes:
  search_title  name + brand + SKU          (strong matches)
  search_text   title + categories + descriptions + attributes   (everything searchable)

A query is normalised the same way and split into words. A product matches when EVERY word occurs somewhere in
search_text. Words are also compared with the spaces removed, so «تمیزکننده» finds «تمیز کننده» and vice versa.
"""

import html
import re
import unicodedata

from django.db.models import Case, IntegerField, Q, TextField, Value, When
from django.db.models.functions import Replace
from django.utils.html import strip_tags

MAX_QUERY_LENGTH = 100
MAX_TOKENS = 8

_CHAR_MAP = str.maketrans(
    {
        "ي": "ی", "ى": "ی", "ئ": "ی", "ې": "ی",  # Arabic yeh forms -> Persian yeh
        "ك": "ک", "ڪ": "ک",  # Arabic kaf -> Persian kaf
        "ۀ": "ه", "ة": "ه", "ہ": "ه", "ھ": "ه",
        "أ": "ا", "إ": "ا", "ٱ": "ا", "آ": "ا",
        "ؤ": "و",
        "‌": " ", "‍": "", "‎": "", "‏": "", " ": " ", "ـ": "",  # ZWNJ, joiners, tatweel
        **{c: str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")},  # Persian digits
        **{c: str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")},  # Arabic-Indic digits
        "،": " ", "؛": " ", "؟": " ", "٫": ".", "٬": "",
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
    title = normalize(" ".join([product.name, product.brand.name if product.brand_id else "", product.sku]))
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


def _squeezed(field):
    return Replace(field, Value(" ", output_field=TextField()), Value("", output_field=TextField()), output_field=TextField())


def apply_search(qs, query):
    """Filter qs to products matching every word of `query` and annotate `_score` (higher = more relevant)."""
    tokens = tokenize(query)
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
    return qs.annotate(
        _score=score
        + Case(When(sku__iexact=str(query)[:MAX_QUERY_LENGTH].translate(_CHAR_MAP).strip(), then=Value(200)), default=Value(0), output_field=IntegerField())
        + Case(When(search_title=phrase, then=Value(100)), default=Value(0), output_field=IntegerField())
        + Case(When(search_title__startswith=phrase, then=Value(40)), default=Value(0), output_field=IntegerField())
        + Case(When(search_title__contains=phrase, then=Value(25)), default=Value(0), output_field=IntegerField())
    )
