"""Registry for public editorial pages. Keep routes, sitemap and metadata in sync."""
RELATIONS = ('does-he-love-me','will-he-text-me','when-will-we-meet','will-we-be-together',
             'should-i-reconcile','will-i-get-married','does-he-miss-me','relationship-future')
RELATIONS += ('does-my-ex-still-love-me','is-he-seeing-someone-else','should-i-text-him-first')
PLANETS = tuple(name+'-sign-today' for name in 'sun moon mercury venus mars jupiter saturn uranus neptune pluto'.split())
DAILY = PLANETS + ('retrograde-planets-today','moon-phase-today')
OBSERVATORY = ('planetary-hours','rising-sign-calculator','moon-sign-calculator','sky-today','birth-chart','synastry')
SKY = ('planetary-positions','void-of-course-moon','retrograde-planets-2027','moon-calendar-2027','mercury-retrograde-today') + OBSERVATORY + DAILY
LEGACY_SLUGS = ('what-is-horary', 'history', 'methods', 'evidence')
NEW_SLUGS = ('horary-question-examples', 'mercury-retrograde-explained', 'zodiac-signs-and-constellations', 'horary-vs-natal', 'how-to-read-horary-chart')
TOOLS = ('horary-calculator','ai-interpretation','relationship-horary','career-horary','lost-items','yes-or-no')
LESSONS = ('will-my-ex-return','will-i-get-the-job','lost-keys-horary','25-horary-questions','interpret-a-chart-yourself')
FEATURES = ('horary-vs-tarot','void-of-course-moon-meaning','will-they-contact-me','horary-houses')
REVISED = ('how-to-read-horary-chart','lost-keys-horary','mercury-retrograde-explained','evidence')
LONDON = 'william-lilly-great-fire-of-london'
NEW_SLUGS += LESSONS + FEATURES + (LONDON,)
FIELD = ('free-horary-calculators','ask-horary-vs-astro-seek','horary-accuracy',
         'horary-for-beginners','regiomontanus-vs-placidus','50-horary-questions',
         'can-chatgpt-read-horary','how-to-use-ai-for-horary','horary-glossary','horary-calculation-method')
NEW_SLUGS += FIELD
ARTICLE_SLUGS = LEGACY_SLUGS + NEW_SLUGS
PUBLICATION_DATE = '2026-11-26'
ARTICLE_DATES = {slug: ('2026-12-08' if slug in ('horary-vs-natal', 'how-to-read-horary-chart') else PUBLICATION_DATE) for slug in NEW_SLUGS}
ARTICLE_DATES.update(dict.fromkeys(FEATURES, '2026-12-29'))
ARTICLE_DATES.update(dict.fromkeys(FIELD, '2026-12-30'))
ARTICLE_DATES[LONDON] = '2026-12-30'
ARTICLE_DATES.update(dict.fromkeys(LESSONS, '2026-12-16'))
ARTICLE_UPDATES = {('ru', slug): '2026-12-09' for slug in ('methods', 'what-is-horary')}

TIME_GUIDE = 'horary-time-and-place'
TIME_LANGS = ('tr','ja')
TIME_PATH = '/articles/' + TIME_GUIDE
ARTICLE_DATES[TIME_GUIDE] = '2026-12-21'
ARTICLE_UPDATES.update({('ru', slug): '2026-12-21' for slug in ('interpret-a-chart-yourself', '25-horary-questions')})

PRACTICE = ('free-horary-chart-guide', 'will-they-text-question')
LIMITED = {TIME_GUIDE: TIME_LANGS, **dict.fromkeys(PRACTICE, ('tr', 'de'))}
ARTICLE_DATES.update(dict.fromkeys(PRACTICE, '2026-12-25'))


HOUSE_GUIDE = 'why-house-cusps-differ'
PRACTICE += (HOUSE_GUIDE,)
LIMITED[HOUSE_GUIDE] = ('fr','it')
ARTICLE_DATES[HOUSE_GUIDE] = '2026-12-28'


FIELD_GUIDES = ('planetary-hours-example', 'applying-separating-aspects')
PRACTICE += FIELD_GUIDES
LIMITED.update(dict.fromkeys(FIELD_GUIDES, ('tr', 'fr')))
ARTICLE_DATES.update(dict.fromkeys(FIELD_GUIDES, '2026-12-29'))


LOCALE_LAUNCH = dict.fromkeys(('az','el','ro'), '2026-12-29')


def extra_articles(lang):
    return tuple(slug for slug, codes in LIMITED.items() if lang in codes)


def translations(path, languages):
    if path.startswith('/articles/'):
        return LIMITED.get(path.removeprefix('/articles/'), tuple(languages))
    return tuple(languages)
