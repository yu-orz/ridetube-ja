#!/usr/bin/env python3
"""Lays out the MGU Store catalog of this repository in dist/release/: catalog.json, the app's OAP package
(without node_modules/oap-sdk: the head unit makes it from an app already on the car), the tool kits (the service, Full-width touch),
jap-node22 (which jap-ridetube-d requires) and the app icon. Upload every file of dist/release/ as an asset of a GitHub
release tagged `catalog`.

jap-node22 is the JustAnotherPU/mgu-apps artifact byte for byte (same id, version, file), so this catalog installs
RideTube on its own; it is never built here. It is taken from --node22 (a path or an https URL), by default the mgu-apps
clone next to this one (dist/, as its tools/jap-node22/build.sh leaves it), else the mgu-apps `catalog` release; either
way it must match the pinned size and sha256 (NODE22).

Build first:  python3 kit/tools/build.py jap_ridetube_ja                  (dist/jap_ridetube_ja@<v>.tgz)
              (cd native/ytdec && make target)
              (cd native/jap-ridetube-d && MGU_STORE=... ./build.sh)      (its dist/)
Then:         python3 tools/release.py [--base URL | --asset-urls JSON] [--node22 PATH|URL]
--base: where the car downloads the assets from; default the public release download of the `catalog`
release. For a private repository, --asset-urls takes a JSON file mapping asset names to GitHub API asset URLs.
After uploading the prepared assets, use --catalog-only with --asset-urls to rewrite just catalog.json.
"""
import argparse, gzip, hashlib, io, json, os, re, shutil, sys, tarfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'yu-orz/ridetube-ja'
APP = 'jap_ridetube_ja'
TOOLS = ('jap-ridetube-d', 'mgu-render-id7-touch')
OPTIONAL = ('mgu-render-id7-touch',)   # offered beside RideTube, never required (RideTube adapts without it)
# mgu-apps' published jap-node22 (its catalog release asset, 2026-11-04) and its catalog entry (release/catalog.js there)
NODE22 = {'version': '22.23.4', 'size': 49203293, 'sha256': 'c62a8e2a3803b858b4d1020cb19746c8bd9ae8b753145f80c5adf7d781692743',
          'url': 'https://github.com/JustAnotherPU/mgu-apps/releases/download/catalog/jap-node22%4022.23.4.tgz'}
NODE22_ENTRY = {'id': 'jap-node22', 'kind': 'tool', 'title': 'Node.js 22',
                'description': "Node.js 22 LTS for the background services of Moonride and RideTube (BMW's apps keep the system Node 8)",
                'requires': {'mgu-deploy': '0.7.0'}, 'uninstallable': True, 'mguHmi': ['ID7'], 'optional': True}
NODE22_NAME = 'jap-node22@%s.tgz' % NODE22['version']
ICON = APP + '.png'


def specs():
    with open(os.path.join(ROOT, 'apps', APP, 'app.json')) as f:
        app = json.load(f)
    tools = {}
    for t in TOOLS:
        with open(os.path.join(ROOT, 'native', t, 'component.json')) as f:
            tools[t] = json.load(f)
    return app, tools


def asset_names(app, tools):
    return ['%s@%s.tgz' % (APP, app['version'])] + [
        '%s@%s.tgz' % (t, c['version']) for t, c in tools.items()
    ] + [NODE22_NAME, ICON]


def check_asset_urls(urls, names):
    pattern = r'https://api\.github\.com/repos/%s/releases/assets/[1-9][0-9]*' % re.escape(REPO)
    if not isinstance(urls, dict):
        raise ValueError('asset URL mapping must be a JSON object')
    names = set(names)
    if not names - {ICON} <= urls.keys() <= names:
        raise ValueError('asset URL mapping must cover all artifact names (the icon is optional)')
    if any(not isinstance(u, str) or not re.fullmatch(pattern, u) for u in urls.values()):
        raise ValueError('asset URLs must be GitHub API release asset URLs for %s' % REPO)
    if len(set(urls.values())) != len(urls):
        raise ValueError('each asset must have a different API URL')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def strip_sdk(src, dst, mtime):
    """The OAP package again, without node_modules/oap-sdk, sorted, owner 0:0, one mtime."""
    with tarfile.open(src, 'r:gz') as t:
        members = [(m, t.extractfile(m).read() if m.isfile() else None) for m in t.getmembers()]
    keep = [(m, d) for m, d in members if 'node_modules/oap-sdk' not in m.name]
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w', format=tarfile.USTAR_FORMAT) as out:
        for m, d in sorted(keep, key=lambda x: x[0].name):
            m.uid = m.gid = 0
            m.uname = m.gname = ''
            m.mtime = mtime
            out.addfile(m, io.BytesIO(d) if d is not None else None)
    with open(dst, 'wb') as f, gzip.GzipFile(fileobj=f, mode='wb', mtime=mtime, filename='') as g:
        g.write(buf.getvalue())
    check_no_sdk(dst)


def check_no_sdk(path):
    with tarfile.open(path, 'r:gz') as t:
        if any('oap-sdk' in m.name or 'oap-sdk' in m.linkname for m in t):
            sys.exit('release.py: oap-sdk left in the package')


def check_node22(path):
    if not os.path.isfile(path):
        sys.exit('release.py: jap-node22: %s missing' % path)
    if os.path.getsize(path) != NODE22['size'] or sha256(path) != NODE22['sha256']:
        sys.exit('release.py: jap-node22: %s is not the mgu-apps artifact (size or sha256 differ)' % path)


def node22(src, out):
    """jap-node22's artifact into out/, checked against NODE22 (a download goes to dist/ first); its file name."""
    name = NODE22_NAME
    if src is None:
        local = os.path.join(ROOT, '..', 'mgu-apps', 'dist', name)
        src = local if os.path.isfile(local) else NODE22['url']
    if src.startswith('https://'):
        import urllib.request
        dl = os.path.join(ROOT, 'dist', name)
        print('jap-node22: downloading %s' % src)
        with urllib.request.urlopen(src, timeout=60) as r, open(dl + '.part', 'wb') as f:
            shutil.copyfileobj(r, f)
        os.replace(dl + '.part', dl)
        src = dl
    check_node22(src)
    shutil.copy(src, os.path.join(out, name))


def check_staged(out, names):
    for name in names:
        f = os.path.join(out, name)
        if not os.path.isfile(f) or os.path.islink(f):
            sys.exit('release.py: %s missing or not a regular asset' % f)
    check_no_sdk(os.path.join(out, names[0]))
    check_node22(os.path.join(out, NODE22_NAME))
    if os.path.getsize(os.path.join(out, ICON)) > 128 * 1024:
        sys.exit('release.py: icon exceeds 128 KiB')


def artifact(path, base, urls):
    name = os.path.basename(path)
    return {'name': name, 'size': os.path.getsize(path), 'sha256': sha256(path), 'url': urls[name] if urls is not None else base + name}


def prepare(app, tools, out, node22_src):
    # ytd.js BUILT: a head unit clock before it skips the certificate dates, so a day still ahead would do that on a
    # car whose clock is right
    built = re.search(r"^const BUILT = '(\d{4}-\d\d-\d\d)';", open(os.path.join(ROOT, 'native', 'jap-ridetube-d', 'ytd.js')).read(), re.M)
    if not built or built.group(1) > time.strftime('%Y-%m-%d', time.gmtime()):
        sys.exit("release.py: ytd.js BUILT must be today's date (UTC) or earlier: %s" % (built and built.group(1)))
    pkg = os.path.join(ROOT, 'dist', '%s@%s.tgz' % (APP, app['version']))
    if not os.path.isfile(pkg):
        sys.exit('release.py: %s missing (python3 kit/tools/build.py %s)' % (pkg, APP))
    mtime = int(os.environ.get('SOURCE_DATE_EPOCH', '0'))
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    node22(node22_src, out)   # before the local package goes (below): a refused jap-node22 costs no rebuild
    strip_sdk(pkg, os.path.join(out, os.path.basename(pkg)), mtime)
    # the local build's packages hold BMW's oap-sdk: only dist/release/ is ever uploaded, so they go
    for f in (pkg, pkg[:-4] + '.mgu'):
        if os.path.exists(f):
            os.remove(f)
    for t, c in tools.items():
        kit = os.path.join(ROOT, 'native', t, 'dist', '%s@%s.tgz' % (t, c['version']))
        if not os.path.isfile(kit):
            sys.exit('release.py: %s missing (cd native/%s && ./build.sh)' % (kit, t))
        shutil.copy(kit, out)
    shutil.copy(os.path.join(ROOT, 'apps', APP, 'icon.png'), os.path.join(out, ICON))


def main():
    ap = argparse.ArgumentParser()
    source = ap.add_mutually_exclusive_group()
    source.add_argument('--base', default='https://github.com/%s/releases/download/catalog/' % REPO)
    source.add_argument('--asset-urls', help='JSON mapping from asset names to GitHub API asset URLs')
    ap.add_argument('--catalog-only', action='store_true', help='use existing dist/release assets without rebuilding them')
    ap.add_argument('--node22', help='%s: a path or an https URL (default: ../mgu-apps/dist, else NODE22 url)' % NODE22_NAME)
    a = ap.parse_args()
    if a.catalog_only and (not a.asset_urls or a.node22 is not None):
        ap.error('--catalog-only requires --asset-urls and does not take --node22')
    out = os.path.join(ROOT, 'dist', 'release')
    app, tools = specs()
    names = asset_names(app, tools)
    urls = None
    if a.asset_urls:
        try:
            with open(a.asset_urls) as f:
                urls = json.load(f)
        except (OSError, ValueError):
            ap.error('cannot read asset URL mapping as JSON')
        try:
            check_asset_urls(urls, names)
        except ValueError as e:
            ap.error(str(e))
    if tools['jap-ridetube-d']['requires'].get('jap-node22') != NODE22['version']:
        sys.exit('release.py: jap-ridetube-d requires jap-node22 %s, NODE22 pins %s'
                 % (tools['jap-ridetube-d']['requires'].get('jap-node22'), NODE22['version']))
    if not a.catalog_only:
        prepare(app, tools, out, a.node22)
    check_staged(out, names)

    def entry(name):
        return artifact(os.path.join(out, name), a.base, urls)

    comps = [{
        'id': APP, 'kind': 'app', 'title': app['title'], 'description': app['description'], 'version': app['version'],
        'artifact': entry(names[0]),
        'requires': {'jap-ridetube-d': tools['jap-ridetube-d']['version'], 'mgu-render': '0.6.11', 'mgu-inputgate': '1.0.0'},
        'uninstallable': True, 'mguHmi': ['ID7'], 'icon': ICON, 'iconSha256': sha256(os.path.join(out, ICON)),
    }]
    for t, c in tools.items():
        e = {'id': t, 'kind': 'tool', 'title': c['title'], 'description': c['description'], 'version': c['version'],
             'artifact': entry('%s@%s.tgz' % (t, c['version'])),
             'requires': c.get('requires', {}), 'uninstallable': bool(c.get('uninstallable')), 'mguHmi': c.get('mguHmi', ['ID7'])}
        if t in OPTIONAL:
            e['optional'] = True
        comps.append(e)
    comps.append(dict(NODE22_ENTRY, version=NODE22['version'], artifact=entry(NODE22_NAME)))
    with open(os.path.join(out, 'catalog.json'), 'w') as f:
        json.dump({'schema': 2, 'components': comps}, f, indent=2)
        f.write('\n')
    for n in sorted(os.listdir(out)):
        print('%10d  %s' % (os.path.getsize(os.path.join(out, n)), n))


if __name__ == '__main__':
    main()
