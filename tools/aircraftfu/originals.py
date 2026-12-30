"""originals.py list|public|private [NAME...]: the originals that aircraft recipes read, and where they go.

An original is the download an aircraft was made from. (a) ones that may be redistributed go into this repository at
src/aces/models/aircraft/<name>/, with LICENSE.txt and CREDITS.md. (b) ones that may not, or may not be clear, go to a private
repository beside it, at aircraft/<name>/ (ACES_PRIVATE, default ../aces-data-private). ACES_SOURCES is the folder they are
copied from (default ../aces-sources). Nothing is deleted or moved: the sources stay. `list` prints the table without copying."""
import hashlib, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SOURCES = os.environ.get('ACES_SOURCES', os.path.join(ROOT, '..', 'aces-sources'))
PRIVATE = os.environ.get('ACES_PRIVATE', os.path.join(ROOT, '..', 'aces-data-private'))
DOCS = os.path.join(ROOT, 'target', 'aces', 'docs')
# never copied: they hold no model a recipe reads
SKIP = ('.wav', '.bak', '.db', '.eff', '.ds_store')

GPL, GPL2P, NC, CC0, BY = 'GPL 2', 'GPL 2 or later', 'CC BY-NC-SA 3.0', 'CC0', 'CC BY 4.0'
# aircraft, folder in the sources (its contents land in the aircraft's folder), licence
PUBLIC = [
    ('airco-dh2', 'dh2/dl/x/Airco-DH2', GPL), ('albatros-b2', 'albatros-dl/x/Albatros-BII', GPL),
    ('albatros-c3', 'albatros-c3/dl', NC), ('albatros-d1', 'albatros-d1/dl', NC), ('albatros-d3', 'albatros-d3/dl', NC),
    ('ansaldo-sva5', 'sva5/dl/x/Ansaldo-SVA5', GPL2P), ('breguet-14', 'dl-Breguet-14/x/Breguet-14', GPL),
    ('caproni-ca3', 'dl-Caproni-Ca3/x/Caproni-Ca3', GPL), ('caudron-g3', 'caudron-g3/dl/x/Caudron-G3', GPL), ('caudron-g4', 'caudron-g4/dl/x/Caudron-G4', GPL),
    ('fokker-dr1', 'fg-src/dr1', GPL2P), ('fokker-e3', 'fokker-e3/dl/x/Fokker-Eindecker-EIII', GPL), ('gotha-g5', 'gotha-g5/dl/x/Gotha-G-V', GPL),
    ('handley-page-o400', 'hp-o400/dl/x/Handley-Page-O-400', GPL), ('nieuport-11', 'nieuport11/dl/x/Nieuport-11', GPL),
    ('raf-be12', 'raf-be12/dl', NC), ('raf-se5a', 'se5a/dl/x/RAF-S-E-5', GPL), ('sopwith-camel', 'camel-dl/x/sopwithCamel', GPL2P),
    ('spad-s7', 'fg-src/spad7', GPL), ('fokker-d8', 'fokker-d8/fokker-d8.zip', BY),
    ('aeg-g4', 'aeg-g4/aeg_g.iv__57418.glb', CC0), ('rumpler-c4', 'rumper-c4/rumpler_c.iv__c.850016.glb', CC0),
    ('sopwith-dolphin', 'sopwith-dolphin/sopwith_5f.1_dolphin.glb', CC0), ('sopwith-pup', 'sopwith-pup/sopwith_pup.glb', CC0),
    ('sopwith-snipe', 'sopwith-snipe/sopwith_7f.1_snipe.glb', CC0), ('sopwith-strutter', 'sopwith-strutter/sopwith_1_12_strutter.glb', CC0),
    ('sopwith-triplane', 'sopwith-triplane/sopwith_triplane.glb', CC0), ('staaken-r6', 'zeppelin-staaken/zeppelin-staaken_r.vi__r.3916.glb', CC0)]
EXTRA = {'albatros-c3': 'albatros-c3/extra', 'albatros-d3': 'albatros-d3/extra'}      # textures from the author's other aircraft, read by the recipe
HELD = {'bristol-scout': ('bristol-scout/dl/Bristol-Scout', NC, 'its download names no repository: the source is not recorded')}
PRIVATE_LIST = [
    ('fokker-d7', ['fokker-d7/FokkerDVII_multiobject.fbx', 'fokker-d7/FokkerDVII_Source.blend', 'fokker-d7/Fokker_DVII_Textures.rar', 'fokker-d7/Fokker_DVII_Additional_Textures.rar']),
    ('halberstadt-d3', ['halberstadt']), ('nieuport-28', ['nieuport-n28']), ('nieuport-17', ['nieuport-n17/Nieuport XVII_12_0_4.zip']),
    ('pfalz-d3', ['pfalz-d3/xplane-Pfalz-DIII1_0_2.zip']), ('siemens-schuckert-d4', ['siemens-schuckert-d4/Siemens Schuckert D-IV .zip']),
    ('spad-s13', ['spad13/SPAD_XIII.zip']), ('albatros-d5', ['albatros-d5a/Albatros_DVa.zip'])]


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def tree(src):
    """(relative path, absolute path) of every file under src that is to be copied."""
    if os.path.isfile(src):
        return [(os.path.basename(src), src)]
    out = []
    models = os.path.isdir(os.path.join(src, 'Models'))      # a FlightGear aircraft: its Models, and the small text files beside them
    for dp, dn, fn in os.walk(src):
        dn.sort()
        rel = os.path.relpath(dp, src)
        if models and rel == '.':
            dn[:] = [d for d in dn if d == 'Models']
        for f in sorted(fn):
            if f.lower().endswith(SKIP):
                continue
            if models and rel == '.' and not (f.lower().endswith(('.txt', '.xml', '.md', '.rtf')) or f in ('COPYING', 'LICENSE')):
                continue
            out.append((os.path.relpath(os.path.join(dp, f), src), os.path.join(dp, f)))
    return out


def sources_of(name):
    """The first lines of the aircraft's record in target/aces/docs: where it came from."""
    path = os.path.join(DOCS, 'models-%s.txt' % name)
    urls = []
    if os.path.exists(path):
        for u in re.findall(r'https?://[^\s)\]>,]+', open(path).read()):
            if u not in urls and 'licenses' not in u and 'wikipedia' not in u:
                urls.append(u.rstrip('.'))
    return urls[:3]


def copy(name, src, dest, licence=None):
    files = tree(os.path.join(SOURCES, src))
    n = size = 0
    for rel, path in files:
        out = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copyfile(path, out)
        n += 1; size += os.path.getsize(path)
    return n, size


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else 'list'
    only = set(sys.argv[2:])
    total = 0
    if what in ('list', 'public'):
        for name, src, licence in PUBLIC:
            if only and name not in only:
                continue
            dest = os.path.join(ROOT, 'src', 'aces', 'models', 'aircraft', name)
            if what == 'list':
                files = tree(os.path.join(SOURCES, src)); size = sum(os.path.getsize(p) for _, p in files); n = len(files)
            else:
                n, size = copy(name, src, dest)
                if name in EXTRA:
                    m, extra = copy(name, EXTRA[name], os.path.join(dest, 'extra')); n += m; size += extra
                lic = os.path.join(DOCS, 'models-%s.license.txt' % name)
                if os.path.exists(lic):
                    shutil.copyfile(lic, os.path.join(dest, 'LICENSE.txt'))
                links = sources_of(name)
                with open(os.path.join(dest, 'CREDITS.md'), 'w') as f:
                    f.write('# %s: the original\n\nLicence: %s. The credit and its terms are in LICENSE.txt, as target/aces/docs gives them.\n\nSource:\n%s\n\n'
                            'Copied as downloaded, less its sounds, dialogs, scripts and splash images, and editor backups, which no recipe reads.\n' % (name, licence, '\n'.join('- ' + u for u in links) or '- (see target/aces/docs/models-%s.txt)' % name))
            total += size
            print('%-22s %-52s %5d files %7.1f MB' % (name, src, n, size / 1e6))
        print('%.1f MB' % (total / 1e6))
    if what == 'private':
        sys.exit('private: not yet')


if __name__ == '__main__':
    main()
