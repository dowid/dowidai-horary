"""Registry for public editorial pages. Keep routes, sitemap and metadata in sync."""
LEGACY_SLUGS = ('what-is-horary', 'history', 'methods', 'evidence')
NEW_SLUGS = ('horary-question-examples', 'mercury-retrograde-explained', 'zodiac-signs-and-constellations', 'horary-vs-natal', 'how-to-read-horary-chart')
ARTICLE_SLUGS = LEGACY_SLUGS + NEW_SLUGS
PUBLICATION_DATE = '2026-11-26'
ARTICLE_DATES = {slug: ('2026-12-08' if slug in ('horary-vs-natal', 'how-to-read-horary-chart') else PUBLICATION_DATE) for slug in NEW_SLUGS}
ARTICLE_UPDATES = {('ru', slug): '2026-12-09' for slug in ('methods', 'what-is-horary')}
