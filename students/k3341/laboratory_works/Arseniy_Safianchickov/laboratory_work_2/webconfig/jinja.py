from django.templatetags.static import static
from django.urls import reverse
from jinja2 import Environment


def environment(**options):
    env = Environment(**options)
    env.globals.update(url=reverse, static=static)
    env.filters["page_url"] = page_url
    env.filters["date_label"] = date_label
    return env


def page_url(query, page):
    parameters = query.copy()
    parameters["page"] = page
    return f"?{parameters.urlencode()}"


def date_label(day):
    return day.strftime("%d.%m.%Y")
