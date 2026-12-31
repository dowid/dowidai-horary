from html import escape

import i18n


def test_localized_videos():
    videos = i18n.article_videos()
    assert len({v['url'] for group in videos.values() for v in group}) == 10
    for lang in i18n.LANGUAGES:
        for path, group in videos.items():
            html = i18n.page(path[1:] + '.html', lang, path)
            assert html.count('YouTube · RU') == len(group), (path, lang)
            for video in group:
                assert html.count(video['url']) == 1
                assert escape(video['titles'][lang]) in html
        assert 'YouTube · RU' not in i18n.page('articles/methods.html', lang, '/articles/methods')


def test_london_video_and_sources():
    path = '/articles/william-lilly-great-fire-of-london'
    for lang in i18n.LANGUAGES:
        html = i18n.page(path[1:] + '.html', lang, path)
        assert html.count('youtube-nocookie.com/embed/DBKHm38NzS8') == 1
        assert f'cc_lang_pref={lang}&amp;cc_load_policy=1' in html
        assert 'object-501732' in html and '15835-h.htm' in html
        assert f'/{lang}{path}' in i18n.page('articles/history.html', lang, '/articles/history')
