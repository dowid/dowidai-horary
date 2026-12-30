import i18n
def test_localized_videos():
    for lang in i18n.LANGUAGES:
        for slug,video in [('lost-keys-horary','YK4R-7kWGJY'),('horary-houses','JonN8obZMjM'),('methods',None)]:
            path='/articles/'+slug
            html=i18n.page('articles/'+slug+'.html',lang,path)
            if video:
                assert html.count(video)==1,(slug,lang)
                assert 'YouTube · RU' in html
            else:
                assert 'YouTube · RU' not in html
