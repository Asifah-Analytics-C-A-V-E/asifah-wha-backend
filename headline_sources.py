"""headline_sources.py -- v1.0, Dec 24 2026 (the same file on all five backends)

The public headline lists show news outlets only. Social posts still reach the
scans and the rhetoric trackers; they are only kept out of the lists that a page
prints. Reason: a keyword search on an open network ("Colombia") also returns
adult spam, and on Dec 24 2026 two such posts reached Colombia's public page.
"""
from urllib.parse import urlparse

_SOCIAL_NAMES = ('bluesky', 'lemmy', 'telegram', 'reddit', 'r/', 'mastodon', 'nitter',
                 'twitter', 'x @', 'truth social', 'truthsocial', 'facebook', 'instagram',
                 'tiktok', 'threads @', 'youtube')
_SOCIAL_HOSTS = ('bsky.app', 'bsky.social', 't.me', 'telegram.me', 'reddit.com', 'redd.it',
                 'x.com', 'twitter.com', 'truthsocial.com', 'facebook.com', 'instagram.com',
                 'tiktok.com', 'threads.net', 'youtube.com', 'youtu.be', 'lemmy.world',
                 'mastodon.social')


def is_social_item(item):
    """True for a social post, whatever shape the backend stores it in."""
    if not isinstance(item, dict):
        return False
    source = item.get('source') or item.get('source_name') or ''
    if isinstance(source, dict):
        source = source.get('name') or ''
    for label in (source, item.get('feed_type'), item.get('source_type')):
        if str(label or '').strip().lower().startswith(_SOCIAL_NAMES):
            return True
    try:
        host = (urlparse(str(item.get('url') or item.get('link') or '')).hostname or '').lower()
    except ValueError:
        return False
    return any(host == h or host.endswith('.' + h) for h in _SOCIAL_HOSTS)


def news_items(items):
    """The list without its social posts. Anything that is not a list passes through."""
    if not isinstance(items, list):
        return items
    return [i for i in items if not is_social_item(i)]


def news_only(payload, keys):
    """A copy of a stored read with the named public lists cut to news outlets.

    It works on what is already saved, so a bad post leaves the page as soon as
    this code is live, not at the next scan. Scores and counts are not touched."""
    if not isinstance(payload, dict):
        return payload
    out = dict(payload)
    for key in keys:
        if key in out:
            out[key] = news_items(out[key])
    return out
