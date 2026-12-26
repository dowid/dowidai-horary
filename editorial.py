"""Registry for public editorial pages. Keep routes, sitemap and metadata in sync."""
RELATIONS = ('does-he-love-me','will-he-text-me','when-will-we-meet','will-we-be-together',
             'should-i-reconcile','will-i-get-married','does-he-miss-me','relationship-future')
SKY = ('planetary-positions','void-of-course-moon','retrograde-planets-2027','moon-calendar-2027','mercury-retrograde-today')
LEGACY_SLUGS = ('what-is-horary', 'history', 'methods', 'evidence')
NEW_SLUGS = ('horary-question-examples', 'mercury-retrograde-explained', 'zodiac-signs-and-constellations', 'horary-vs-natal', 'how-to-read-horary-chart')
TOOLS = ('horary-calculator','ai-interpretation','relationship-horary','career-horary','lost-items','yes-or-no')
LESSONS = ('will-my-ex-return','will-i-get-the-job','lost-keys-horary','25-horary-questions','interpret-a-chart-yourself')
NEW_SLUGS += LESSONS
ARTICLE_SLUGS = LEGACY_SLUGS + NEW_SLUGS
PUBLICATION_DATE = '2026-11-26'
ARTICLE_DATES = {slug: ('2026-12-08' if slug in ('horary-vs-natal', 'how-to-read-horary-chart') else PUBLICATION_DATE) for slug in NEW_SLUGS}
ARTICLE_DATES.update(dict.fromkeys(LESSONS, '2026-12-16'))
ARTICLE_UPDATES = {('ru', slug): '2026-12-09' for slug in ('methods', 'what-is-horary')}

TIME_GUIDE = 'horary-time-and-place'
TIME_LANGS = ('tr','ja')
TIME_PATH = '/articles/' + TIME_GUIDE
ARTICLE_DATES[TIME_GUIDE] = '2026-12-21'
ARTICLE_UPDATES.update({('ru', slug): '2026-12-21' for slug in ('interpret-a-chart-yourself', '25-horary-questions')})

def translations(path, languages):
    return tuple(code for code in languages if path != TIME_PATH or code in TIME_LANGS)
