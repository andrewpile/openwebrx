import html


class Markup(str):
    """
    Text that is HTML already. Any other text gets escaped on its way into a page, so that names
    and messages always show up the way they were written.
    """

    def __add__(self, other):
        return join([self, other])

    def __radd__(self, other):
        return join([other, self])


def escape(value) -> Markup:
    return value if isinstance(value, Markup) else Markup(html.escape(str(value)))


def render(template: str, *args, **kwargs) -> Markup:
    """Works like str.format(), with a template that is HTML."""
    return Markup(template.format(*map(escape, args), **{k: escape(v) for k, v in kwargs.items()}))


def join(parts, separator: Markup = Markup("")) -> Markup:
    return Markup(str.join(separator, map(escape, parts)))
