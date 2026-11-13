"""Cleaning of the HTML that staff write in the editor.

The article body is stored and served as HTML and the frontend renders it as HTML, so anything the editor (or a
pasted text, or a direct database write) could smuggle in, such as <script>, on* handlers or javascript: links, is
removed here before it is saved. Only the tags the editor can produce are kept.
"""

import nh3

TAGS = {
    "p", "br", "h2", "h3", "h4", "strong", "em", "u", "s", "sub", "sup", "blockquote", "hr",
    "ul", "ol", "li", "a", "img", "figure", "figcaption",
    "table", "thead", "tbody", "tr", "th", "td",
}
ATTRIBUTES = {
    "*": {"class", "dir"},
    "a": {"href", "target"},
    "img": {"src", "alt", "width", "height"},
    "td": {"colspan", "rowspan"},
    "th": {"colspan", "rowspan"},
}


def clean_html(html):
    return nh3.clean(
        html or "",
        tags=TAGS,
        attributes=ATTRIBUTES,
        url_schemes={"http", "https", "mailto", "tel"},
        link_rel="noopener noreferrer",
    )
