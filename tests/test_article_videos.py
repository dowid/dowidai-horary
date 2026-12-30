from html import escape

import i18n


def test_localized_videos():
    videos = i18n.article_videos()
    assert len({v['url'] for group in videos.values() for v in group}) == 9
    for lang in i18n.LANGUAGES:
        for path, group in videos.items():
            html = i18n.page(path[1:] + '.html', lang, path)
            assert html.count('YouTube · RU') == len(group), (path, lang)
            for video in group:
                assert html.count(video['url']) == 1
                assert escape(video['titles'][lang]) in html
        assert 'YouTube · RU' not in i18n.page('articles/methods.html', lang, '/articles/methods')
