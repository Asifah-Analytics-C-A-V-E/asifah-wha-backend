"""
us_spoke_countries.py -- Asifah Analytics -- WHA backend
v1.0.0 -- 24 December 2026

US lines for the Western Hemisphere trackers that do not use the shared
engine. The engine countries (Argentina, Bolivia, Canada, Honduras, Mexico,
Panama, Paraguay) pass their own relationship and `why` from their config.
us_spokes.py (shared) does the reading and grading, on articles already
fetched. Facts checked 24 December 2026.
"""
import us_spokes

COUNTRIES = {
    'venezuela': {
        'node_class': 'transition_sponsor',
        'why': ('Since US forces captured Maduro in January 2026, Washington has recognized Delcy Rodr\u00edguez\u2019s '
                'interim government and controls Venezuela\u2019s oil exports. No election date is set, which is the thing to watch.'),
    },
    'chile': {
        'node_class': 'hemispheric_partner',
        'why': ('The Kast government, in office since March 2026, leans toward Washington on security and critical '
                'minerals, while China still buys about half of Chile\u2019s copper.'),
    },
    'peru': {
        'node_class': 'hemispheric_partner',
        'why': ('Washington named Peru a major non-NATO ally in January 2026, while China runs the Chancay '
                'megaport. Both powers are courting the same partner, and its copper.'),
    },
}


def run(country, articles, **extra):
    """Write spoke:us:<country>. Returns the payload, or None. Never raises."""
    try:
        cfg = dict(COUNTRIES.get(country, {}), **extra)
        return us_spokes.update(country, articles, source='rhetoric_tracker_%s' % country, **cfg)
    except Exception as e:
        print('[US spokes] %s skipped: %s' % (country, str(e)[:120]))
        return None
