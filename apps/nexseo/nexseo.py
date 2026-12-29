#!/usr/bin/env python3
"""NexSEO: free keyword research and page checks. No account, no paid data.

Sources: Google and DuckDuckGo autocomplete (what people type), Google Trends
(how interest moves), and the pages themselves. Nothing here needs a key.
Demand is shown as a 0-100 trend score, not as searches per month: nobody
gives that number away for free, and a made-up number is worse than none.
"""
import argparse
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "0.1.2"
AGENT = "Mozilla/5.0 (compatible; NexSEO/%s; +https://github.com/md46-rgb/NexHub)" % VERSION
LETTERS = "abcdefghijklmnopqrstuvwxyz"
QUESTIONS = ["how", "what", "why", "best", "vs", "near me", "for beginners", "price", "free", "review"]
# A suggestion that starts with one of these is a half sentence, not a keyword.
STOP_START = {"or", "and", "the", "a", "an", "of", "to", "in", "on", "at", "is", "are", "vs", "but", "for", "with"}


class SeoError(Exception):
    """One plain message for the person."""


COOKIE = {"value": "CONSENT=YES+"}


def prime_trends():
    """Google Trends hands out a cookie on the first visit and refuses without it."""
    try:
        request = urllib.request.Request("https://trends.google.com/trends/explore", headers={"User-Agent": AGENT})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=15) as response:
            parts = [c.split(";")[0] for c in response.headers.get_all("Set-Cookie") or []]
        if parts:
            COOKIE["value"] = "; ".join(["CONSENT=YES+"] + parts)
    except Exception:
        pass


def get(url, headers=None, tries=3):
    request = urllib.request.Request(url, headers=dict({"User-Agent": AGENT}, **(headers or {})))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for attempt in range(tries):
        try:
            with opener.open(request, timeout=20) as response:
                return response.read().decode(response.headers.get_content_charset() or "utf-8", "replace")
        except urllib.error.HTTPError as error:
            if error.code in (429, 503) and attempt + 1 < tries:
                time.sleep(5 * (attempt + 1))
                continue
            host = urllib.parse.urlsplit(url).netloc
            if error.code in (429, 503):
                raise SeoError("%s is busy right now and asked us to wait. This is their limit, not a fault here. "
                               "Try again in a few minutes." % host)
            raise SeoError("%s answered %d. Wait a minute and try again." % (host, error.code))
        except OSError as error:
            if attempt + 1 < tries:
                time.sleep(1 + attempt)
                continue
            raise SeoError("Could not reach %s (%s)" % (urllib.parse.urlsplit(url).netloc, error))


def suggest(word, country="us", language="en"):
    """What search engines suggest after this word. Two sources, so one outage is not the end."""
    found = []
    query = urllib.parse.quote(word)
    try:
        raw = get("https://suggestqueries.google.com/complete/search?client=firefox&hl=%s&gl=%s&q=%s" % (language, country, query))
        found += json.loads(raw)[1]
    except (SeoError, ValueError, IndexError):
        pass
    try:
        raw = get("https://duckduckgo.com/ac/?type=list&q=" + query)
        found += [item for item in json.loads(raw)[1] if isinstance(item, str)]
    except (SeoError, ValueError, IndexError):
        pass
    return found


def sensible(idea, word):
    """Keep real keywords, drop the half sentences autocomplete sometimes returns."""
    idea = re.sub(r"\s+", " ", idea).strip().lower()
    if len(idea) < 3 or idea.split()[0] in STOP_START:
        return ""
    seed = [t for t in re.findall(r"[\w']+", word.lower()) if t not in STOP_START]
    return idea if all(token in idea for token in seed) else ""


def keywords(word, country="us", language="en", deep=False):
    """Keyword ideas: the word itself, then the word plus each letter and question."""
    seen = {}
    parts = [""] + ["%s " % q for q in QUESTIONS] + ([" " + letter for letter in LETTERS] if deep else [])
    for part in parts:
        text = (part + word) if part.endswith(" ") else (word + part)
        for idea in suggest(text, country, language):
            idea = sensible(idea, word)
            if idea:
                seen[idea] = seen.get(idea, 0) + 1
        time.sleep(0.12)
    if not seen:
        raise SeoError("No ideas came back. Check the spelling, or try again in a minute.")
    return sorted(seen, key=lambda k: (-seen[k], len(k)))


def trends(words, country="", months=12):
    """Google Trends interest, 0 to 100, and the direction of the last quarter."""
    words = [w for w in words if w][:5]
    if not words:
        raise SeoError("Give at least one word.")
    prime_trends()
    token_url = ("https://trends.google.com/trends/api/explore?hl=en-US&tz=0&req=" + urllib.parse.quote(json.dumps(
        {"comparisonItem": [{"keyword": w, "geo": country, "time": "today %d-m" % months} for w in words], "category": 0, "property": ""})))
    raw = get(token_url, {"Cookie": COOKIE["value"], "Accept-Language": "en-US,en;q=0.9"})
    try:
        widgets = json.loads(raw[raw.index("{"):])["widgets"]
        widget = [w for w in widgets if w.get("id") == "TIMESERIES"][0]
    except (ValueError, KeyError, IndexError):
        raise SeoError("Google Trends did not answer as expected. Try again in a minute.")
    data_url = ("https://trends.google.com/trends/api/widgetdata/multiline?hl=en-US&tz=0&req="
                + urllib.parse.quote(json.dumps(widget["request"])) + "&token=" + urllib.parse.quote(widget["token"]))
    raw = get(data_url, {"Cookie": COOKIE["value"], "Accept-Language": "en-US,en;q=0.9"})
    rows = json.loads(raw[raw.index("{"):])["default"]["timelineData"]
    out = []
    for number, word in enumerate(words):
        series = [row["value"][number] for row in rows if row.get("value")]
        if not series:
            out.append({"keyword": word, "note": "no data"})
            continue
        last, before = series[-13:], series[-26:-13] or series[:13]
        out.append({"keyword": word, "peak": max(series), "average": round(sum(series) / len(series), 1),
                    "recent_average": round(sum(last) / len(last), 1),
                    "direction": direction(sum(last) / len(last), sum(before) / len(before))})
    return out


def direction(now, before):
    if before <= 0:
        return "new"
    change = (now - before) / before * 100
    return ("rising fast" if change > 25 else "rising" if change > 8 else
            "falling fast" if change < -25 else "falling" if change < -8 else "steady")


def tag(page, name):
    found = re.search(r"<%s[^>]*>(.*?)</%s>" % (name, name), page, re.I | re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", found.group(1)))).strip() if found else ""


def meta(page, name):
    found = re.search(r'<meta[^>]+name=["\']%s["\'][^>]*content=["\'](.*?)["\']' % name, page, re.I | re.S) or \
            re.search(r'<meta[^>]+content=["\'](.*?)["\'][^>]*name=["\']%s["\']' % name, page, re.I | re.S)
    return re.sub(r"\s+", " ", html.unescape(found.group(1))).strip() if found else ""


def check(url, word=None):
    """The on-page checks an SEO tool does: title, description, headings, images, links, speed."""
    if not re.match(r"https?://[^\s/]+\.[^\s/]", url or "", re.I):
        raise SeoError("Give a full web address that starts with http:// or https://")
    started = time.time()
    page = get(url)
    seconds = round(time.time() - started, 2)
    title, description = tag(page, "title"), meta(page, "description")
    h1s = re.findall(r"<h1[^>]*>(.*?)</h1>", page, re.I | re.S)
    images = re.findall(r"<img\b[^>]*>", page, re.I)
    words = len(re.findall(r"[A-Za-z\u0080-\uffff']+", re.sub(r"(?is)<(script|style).*?</\1>|<[^>]+>", " ", page)))
    host = urllib.parse.urlsplit(url).netloc
    links = re.findall(r'<a\b[^>]+href=["\'](.*?)["\']', page, re.I)
    outside = [l for l in links if l.startswith("http") and host not in l]
    report = {"url": url, "load_seconds": seconds, "page_kilobytes": round(len(page) / 1024),
              "title": title, "title_length": len(title), "description": description, "description_length": len(description),
              "h1_count": len(h1s), "h1": [re.sub(r"<[^>]+>", "", h).strip()[:80] for h in h1s[:3]],
              "h2_count": len(re.findall(r"<h2[\s>]", page, re.I)), "word_count": words,
              "images": len(images), "images_without_alt": len([i for i in images if not re.search(r'alt=["\'][^"\']', i, re.I)]),
              "links": len(links), "links_to_other_sites": len(outside),
              "has_canonical": bool(re.search(r'rel=["\']canonical', page, re.I)),
              "has_viewport": bool(meta(page, "viewport")),
              "has_structured_data": bool(re.search(r"application/ld\+json", page, re.I))}
    problems = []
    if not title:
        problems.append("No title. Give the page a title of about 50 to 60 characters.")
    elif not 15 <= len(title) <= 65:
        problems.append("The title is %d characters. Aim for 50 to 60." % len(title))
    if not description:
        problems.append("No description. Write one of about 150 characters.")
    elif not 70 <= len(description) <= 165:
        problems.append("The description is %d characters. Aim for 120 to 160." % len(description))
    if report["h1_count"] == 0:
        problems.append("No H1 heading. Every page needs one.")
    elif report["h1_count"] > 1:
        problems.append("%d H1 headings. Keep one." % report["h1_count"])
    if report["images_without_alt"]:
        problems.append("%d of %d images have no alt text." % (report["images_without_alt"], report["images"]))
    if words < 300:
        problems.append("Only about %d words. Thin pages rank badly." % words)
    if not report["has_viewport"]:
        problems.append("No viewport tag, so the page may not fit phones.")
    if not report["has_canonical"]:
        problems.append("No canonical link, so copies of this page can compete with it.")
    if not report["has_structured_data"]:
        problems.append("No structured data, so rich results are unlikely.")
    if seconds > 2.5:
        problems.append("The page took %.1f seconds to answer. Under 2.5 is better." % seconds)
    if word:
        low = word.lower()
        where = [name for name, text in (("title", title), ("description", description), ("H1", " ".join(h1s)), ("URL", url)) if low in text.lower()]
        report["keyword"] = {"word": word, "found_in": where or ["nowhere"]}
        for name in ("title", "description", "H1"):
            if name not in where:
                problems.append("'%s' is not in the %s." % (word, name))
    report["problems"] = problems
    report["score"] = max(0, 100 - 9 * len(problems))
    return report


def show(data):
    print(json.dumps(data, ensure_ascii=False, indent=1) if not sys.stdout.isatty() else pretty(data))


def pretty(data):
    if isinstance(data, list) and data and isinstance(data[0], str):
        return "\n".join(data)
    return json.dumps(data, ensure_ascii=False, indent=1)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="nexseo", description="Free keyword research and page checks.")
    parser.add_argument("--version", action="version", version="NexSEO " + VERSION)
    commands = parser.add_subparsers(dest="command", metavar="command")
    one = commands.add_parser("keywords", help="keyword ideas people really type")
    one.add_argument("word")
    one.add_argument("--country", default="us")
    one.add_argument("--language", default="en")
    one.add_argument("--deep", action="store_true", help="many more ideas, slower")
    two = commands.add_parser("trend", help="how interest moves (Google Trends)")
    two.add_argument("words", nargs="+")
    two.add_argument("--country", default="", help="such as BD or US")
    three = commands.add_parser("check", help="check a page")
    three.add_argument("url")
    three.add_argument("--word", help="the keyword this page is for")
    args = parser.parse_args(argv)
    try:
        if args.command == "keywords":
            show(keywords(args.word, args.country, args.language, args.deep))
        elif args.command == "trend":
            show(trends(args.words, args.country))
        elif args.command == "check":
            show(check(args.url, args.word))
        else:
            parser.print_help()
    except SeoError as error:
        print("Problem: %s" % error, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
