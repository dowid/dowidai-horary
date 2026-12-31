"""Run python -m scripts.indexnow after release. Add --send to submit public pages."""
import argparse
import httpx
from editorial import FIELD
from i18n import LANGUAGES
from seo import BASE, INDEXNOW_KEY


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--send', action='store_true')
    args = parser.parse_args()
    key = INDEXNOW_KEY
    urls = [f'{BASE}/{lang}/articles/{slug}' for lang in LANGUAGES for slug in FIELD]
    urls += [f'{BASE}/{lang}/articles' for lang in LANGUAGES]
    print(len(urls), 'public URLs on', BASE)
    if not args.send:
        return
    with httpx.Client(timeout=30) as client:
        check = client.get(f'{BASE}/{key}.txt')
        check.raise_for_status()
        if check.text.strip() != key or 'noindex' in check.headers.get('x-robots-tag','').lower():
            raise SystemExit('Production key unavailable')
        sitemap = client.get(BASE+'/sitemap.xml')
        sitemap.raise_for_status()
        if not all(f'<loc>{url}</loc>' in sitemap.text for url in urls):
            raise SystemExit('Publish the articles first')
        result = client.post('https://api.indexnow.org/indexnow',json={
            'host':httpx.URL(BASE).host, 'key':key,'urlList':urls})
        result.raise_for_status()
        print('IndexNow response', result.status_code)


if __name__ == '__main__':
    main()
