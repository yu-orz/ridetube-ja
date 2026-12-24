#!/usr/bin/env python3
"""Publish the prepared dist/release/ to the private GitHub catalog release."""
import argparse, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

import release

TAG = 'catalog'
REPO = 'github.com/' + release.REPO
API = 'repos/' + release.REPO
OUT = Path(release.ROOT) / 'dist' / 'release'
CATALOG = OUT / 'catalog.json'


def gh(*args):
    env = dict(os.environ, GH_PROMPT_DISABLED='1')
    env.pop('GH_DEBUG', None)
    # Leave authentication to gh; never log its request, response or environment.
    result = subprocess.run(['gh', *args], env=env, capture_output=True, text=True)
    if result.returncode != 0:
        reasons = (
            (r'\b401\b|bad credentials|authentication required|\blogin\b', 'authentication needed'),
            (r'rate limit', 'rate limit reached'),
            (r'\b403\b|resource not accessible|forbidden', 'permission denied'),
            (r'\b404\b|not found', 'not found'),
            (r'dial tcp|connection refused|no such host|timeout|timed out', 'network error'),
        )
        reason = next((label for pattern, label in reasons if re.search(pattern, result.stderr.lower())),
                      "see gh's message by running the command yourself")
        sys.exit('publish.py: gh %s failed (exit %d): %s' % (' '.join(args[:2]), result.returncode, reason))
    return result.stdout


def api(endpoint, query):
    return gh('api', '--hostname', 'github.com', '--paginate', API + endpoint, '--jq', query)


def catalog_release_id():
    ids = api('/releases', '.[] | select(.tag_name == "catalog") | .id').split()
    if not ids:
        return None
    if len(ids) != 1 or not re.fullmatch(r'[1-9][0-9]*', ids[0]):
        sys.exit('publish.py: expected exactly one valid catalog release ID')
    return ids[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true', help='print the plan without invoking gh or rewriting the catalog')
    args = parser.parse_args()
    expected = release.asset_names(*release.specs())
    names = sorted(expected)
    if not OUT.is_dir() or OUT.is_symlink():
        parser.error('prepare dist/release with tools/release.py first')
    if {p.name for p in OUT.iterdir()} - set(names) - {CATALOG.name}:
        parser.error('dist/release contains unexpected files; prepare a clean release first')
    if CATALOG.is_symlink() or (CATALOG.exists() and not CATALOG.is_file()):
        parser.error('catalog.json must be a regular file')
    release.check_staged(OUT, expected)

    print('1. Create or reuse the %s release in %s.' % (TAG, release.REPO), flush=True)
    print('2. Upload or replace: ' + ', '.join(names), flush=True)
    print('3. Read asset API URLs with gh api and write a temporary JSON mapping.', flush=True)
    print('4. Rewrite dist/release/catalog.json with release.py --catalog-only --asset-urls.', flush=True)
    print('5. Upload or replace catalog.json last.', flush=True)
    if args.dry_run:
        return

    release_id = catalog_release_id()
    if release_id is None:
        gh('release', 'create', TAG, '--repo', REPO, '--title', TAG, '--notes', 'MGU Store catalog')
        print('Waiting for the catalog release to appear in the GitHub API...', flush=True)
        for _ in range(10):
            time.sleep(3)
            release_id = catalog_release_id()
            if release_id is not None:
                break
        else:
            sys.exit('publish.py: created catalog release not found')

    gh('release', 'upload', TAG, '--repo', REPO, '--clobber', *(str(OUT / n) for n in names))
    rows = api('/releases/%s/assets' % release_id, '.[] | [.name, .url] | @tsv')
    urls = {}
    for row in rows.splitlines():
        name, _, url = row.partition('\t')
        if name in names:
            urls[name] = url
    if set(urls) != set(names):
        sys.exit('publish.py: not all uploaded assets were found in the release')
    try:
        release.check_asset_urls(urls, names)
    except ValueError as e:
        sys.exit('publish.py: %s' % e)
    with tempfile.TemporaryDirectory() as tmp:
        mapping = Path(tmp) / 'asset-urls.json'
        mapping.write_text(json.dumps(urls), encoding='utf-8')
        subprocess.run([sys.executable, str(Path(__file__).with_name('release.py')),
                        '--catalog-only', '--asset-urls', str(mapping)], check=True)
    gh('release', 'upload', TAG, '--repo', REPO, '--clobber', str(CATALOG))


if __name__ == '__main__':
    main()
