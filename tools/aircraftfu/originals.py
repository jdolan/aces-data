"""originals.py list|public|private [NAME...]: the originals that aircraft recipes read, and where they go.

An original is the download an aircraft was made from. (a) ones that may be redistributed go into this repository at
src/aces/models/aircraft/<name>/, with LICENSE.txt and CREDITS.md. (b) ones that may not, or may not be clear, go to a private
repository beside it, at aircraft/<name>/ (ACES_PRIVATE, default ../aces-data-private). ACES_SOURCES is the folder they are
copied from (default ../aces-sources). Nothing is deleted or moved: the sources stay. `list` prints the table without copying."""
import hashlib, os, re, shutil, subprocess, sys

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
SOURCE_NOTE = {'raf-be12': "FGMEMBERS-NONGPL's RAF-BE12 (FlightGear), commit 7c6b6e9 of 17 January 2018"}
HELD = {'bristol-scout': ('bristol-scout/dl/Bristol-Scout', NC, 'its download names no repository: the source is not recorded')}
PRIVATE_LIST = [
    ('fokker-d7', ['fokker-d7/FokkerDVII_multiobject.fbx', 'fokker-d7/FokkerDVII_Source.blend', 'fokker-d7/Fokker_DVII_Textures.rar', 'fokker-d7/Fokker_DVII_Additional_Textures.rar']),
    ('halberstadt-d3', ['halberstadt']), ('nieuport-28', ['nieuport-n28']), ('nieuport-17', ['nieuport-n17/Nieuport XVII_12_0_4.zip']),
    ('pfalz-d3', ['pfalz-d3/xplane-Pfalz-DIII1_0_2.zip']), ('siemens-schuckert-d4', ['siemens-schuckert-d4/Siemens Schuckert D-IV .zip']),
    ('spad-s13', ['spad13/SPAD_XIII.zip']), ('albatros-d5', ['albatros-d5a/Albatros_DVa.zip'])]


# the last commit with each aircraft's models before they were thinned (its NOTES.md names it); * is noted in NOTE.txt
UNTHINNED = {}
for _names, _rev in (
        ('gotha-g5 fokker-d7 fokker-d8', 'db49091c'), ('sopwith-camel', '370dc25e'), ('caproni-ca3 caudron-g3', '247425d4'),
        ('albatros-b2 fokker-dr1 fokker-e3 spad-s7', '718e1778'),
        ('airco-dh2 albatros-c3 albatros-d1 albatros-d3 albatros-d5 ansaldo-sva5 breguet-14 bristol-scout handley-page-o400 nieuport-11 '
         'raf-be12 raf-se5a spad-s13 halberstadt-d3', '462087e0'),
        ('nieuport-17 nieuport-28 siemens-schuckert-d4', '2f4b68f2'), ('caudron-g4', '06e2ca4e'),
        ('aeg-g4 sopwith-strutter sopwith-triplane staaken-r6 rumpler-c4', 'd0c6b4f0'), ('sopwith-pup sopwith-dolphin', 'b74fbcb4'),
        ('sopwith-snipe', '52870613'), ('pfalz-d3', 'e56f445d')):
    for _n in _names.split():
        UNTHINNED[_n] = _rev
UNTHINNED_NOTE = {
    'halberstadt-d3': 'This is 462087e0, before the closing of its top corners (seam.py) and its bake; the shipped model has them.',
    'sopwith-pup': 'The cowl edits 3a204ec5 and 32626fd3 came after the thinning, so this model lacks them.',
    'sopwith-snipe': 'The nose edge 3fda0d02 came after the thinning, so this model lacks it.',
    'caudron-g4': 'After the 2 mm engine reduction and the wooden hubs; before the thinning of the airframe.',
    'pfalz-d3': 'The parent of 2ba88a36, which took what nobody sees from the airframe.'}


# the folders of prepared copies (upscales and work folders) that recipes read, per aircraft, in the sources
PREPARED = {
    'airco-dh2': ['dh2/up'], 'albatros-b2': ['albatros-b2-up'], 'albatros-c3': ['albatros-c3/up'], 'albatros-d1': ['albatros-d1/up'],
    'albatros-d3': ['albatros-d3/up'], 'ansaldo-sva5': ['sva5/up'], 'breguet-14': ['breguet-14-up', 'breguet14'],
    'bristol-scout': ['bristol-scout/up'], 'caproni-ca3': ['ca3'], 'caudron-g3': ['caudron-g3-up', 'caudron-g3'],
    'caudron-g4': ['caudron-g4-up', 'caudron-g4'], 'handley-page-o400': ['hp-o400/up'], 'raf-be12': ['raf-be12/up'],
    'raf-se5a': ['se5a/up', 'se5a'], 'sopwith-camel': ['camel/up'], 'albatros-d5': ['albatros-d5a/up', 'albatros-d5a/prop'],
    'nieuport-17': ['nieuport-n17/up'], 'siemens-schuckert-d4': ['siemens-schuckert-d4/up', 'siemens-schuckert-d4/unwrapped'],
    'spad-s13': ['spad13/up'], 'pfalz-d3': ['pfalz-d3/tex.zip']}
# folders a recipe reads under a name its text does not spell out: all their files
WHOLE = {'albatros-b2': ['albatros/stage', 'albatros/tmp'], 'albatros-d3': ['albatros-d3/clean']}


def named_in_recipe(name, folders):
    """The files in the folders whose name (or its stem) appears in the aircraft's recipe scripts: what a recipe reads, by the look of it."""
    text = ''
    rdir = os.path.join(ROOT, 'scripts', 'aces', 'aircraft', name)
    for f in sorted(os.listdir(rdir)):
        if f.endswith(('.sh', '.py')):
            text += open(os.path.join(rdir, f), errors='replace').read()
    found = {}
    for d in folders:
        full = os.path.join(SOURCES, d)
        paths = [full] if os.path.isfile(full) else [os.path.join(dp, f) for dp, dn, fn in os.walk(full) for f in sorted(fn)]
        for path in paths:
            f = os.path.basename(path)
            if f == '.DS_Store' or f.endswith(('.py', '.sh', '.log', '.txt', '.md', '.md5')):
                continue
            if f in text or os.path.splitext(f)[0] in text:
                found[os.path.relpath(path, SOURCES)] = path
    return found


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


def copy_all(src, dest):
    """A file, or a folder with all its files (nothing is left out of a private original)."""
    n = size = 0
    if os.path.isfile(src):
        shutil.copyfile(src, os.path.join(dest, os.path.basename(src))); return 1, os.path.getsize(src)
    base = dest
    for dp, dn, fn in os.walk(src):
        for f in fn:
            if f == '.DS_Store':
                continue
            out = os.path.join(base, os.path.relpath(os.path.join(dp, f), src))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            shutil.copyfile(os.path.join(dp, f), out); n += 1; size += os.path.getsize(out)
    return n, size


LIMIT = 95 * 1000 * 1000


def split_big(folder):
    """A file over 95 MB (GitHub refuses 100) is cut in parts, with a script that joins them and its sha256."""
    done = []
    for dp, dn, fn in os.walk(folder):
        for f in fn:
            path = os.path.join(dp, f)
            if os.path.getsize(path) > LIMIT and '.part-' not in f:
                digest = sha256(path)
                subprocess.run(['split', '-b', '80m', path, path + '.part-'], check=True)
                os.remove(path)
                with open(path + '.join.sh', 'w') as j:
                    j.write('#!/bin/sh\n# joins %s.part-* into %s and checks it\ncd "$(dirname "$0")" && cat "%s".part-* > "%s" && echo "%s  %s" | shasum -a 256 -c -\n' % (f, f, f, f, digest, f))
                os.chmod(path + '.join.sh', 0o755)
                done.append(path)
    return done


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
                text = open(lic).read() if os.path.exists(lic) else ''
                links = sources_of(name)
                if licence in (CC0, BY):
                    # that file describes the finished model, which has parts from other sources; the original's is its first paragraph
                    text = text.split('Changed here')[0].rstrip() + '\n'
                    links = [u for u in re.findall(r'https?://[^\s,)]+', text.split('\n')[0])]
                if name in SOURCE_NOTE:
                    links = [SOURCE_NOTE[name]]
                if text:
                    with open(os.path.join(dest, 'LICENSE.txt'), 'w') as f:
                        f.write(text)
                with open(os.path.join(dest, 'CREDITS.md'), 'w') as f:
                    f.write('# %s: the original\n\nLicence of the original: %s. Its credit and terms are in LICENSE.txt, as target/aces/docs gives them.\n'
                            '%s\nSource:\n%s\n\n%s\n'
                            % (name, licence, 'The finished model has parts from other sources, with their own licences: see target/aces/docs/models-%s.license.txt.\n' % name if licence in (CC0, BY) else '',
                               '\n'.join('- ' + u for u in links) or '- not recorded in target/aces/docs',
                               'The file is as downloaded.' if licence in (CC0, BY) else 'Copied as downloaded, less its sounds, dialogs, scripts and splash images, and editor backups, which no recipe reads.'))
            total += size
            print('%-22s %-52s %5d files %7.1f MB' % (name, src, n, size / 1e6))
        print('%.1f MB' % (total / 1e6))
    if what == 'unthinned':
        import tarfile, io
        for name, rev in sorted(UNTHINNED.items()):
            if only and name not in only:
                continue
            dest = os.path.join(PRIVATE, 'aircraft', name, 'unthinned')
            os.makedirs(dest, exist_ok=True)
            tar = subprocess.run(['git', '-C', ROOT, 'archive', rev, 'target/aces/models/aircraft/%s' % name], capture_output=True, check=True).stdout
            n = size = 0
            with tarfile.open(fileobj=io.BytesIO(tar)) as t:
                for m in t.getmembers():
                    if m.isfile() and m.name.endswith('.obj'):
                        out = os.path.join(dest, os.path.basename(m.name))
                        with open(out, 'wb') as f:
                            f.write(t.extractfile(m).read())
                        n += 1; size += m.size
            full = subprocess.run(['git', '-C', ROOT, 'rev-parse', rev], capture_output=True, text=True, check=True).stdout.strip()
            date = subprocess.run(['git', '-C', ROOT, 'log', '-1', '--format=%cs', rev], capture_output=True, text=True, check=True).stdout.strip()
            with open(os.path.join(dest, 'NOTE.txt'), 'w') as f:
                f.write('%s: the OBJs of aces-data at commit %s (%s), before the aircraft was thinned.\n%d files, %.1f MB.\n%s\n'
                        'Textures and materials are those of the shipped aircraft. aces-data\'s history will be rewritten, and this commit id with it.\n'
                        % (name, full, date, n, size / 1e6, UNTHINNED_NOTE.get(name, '')))
            for big in split_big(dest):
                print('split', big)
            print('%-22s %s %3d files %7.1f MB' % (name, rev, n, size / 1e6))
    if what == 'prepared':
        for name, folders in sorted(dict((k, PREPARED.get(k, [])) for k in set(PREPARED) | set(WHOLE)).items()):
            if only and name not in only:
                continue
            dest = os.path.join(PRIVATE, 'aircraft', name, 'prepared')
            found = named_in_recipe(name, folders)
            for d in WHOLE.get(name, []):
                folders = folders + [d]
                for dp, dn, fn in os.walk(os.path.join(SOURCES, d)):
                    for f in fn:
                        if f != '.DS_Store':
                            found[os.path.relpath(os.path.join(dp, f), SOURCES)] = os.path.join(dp, f)
            n = size = 0; left = []
            for rel, path in sorted(found.items()):
                if os.path.getsize(path) > LIMIT:
                    left.append(rel); continue
                out = os.path.join(dest, rel)
                os.makedirs(os.path.dirname(out), exist_ok=True)
                shutil.copyfile(path, out); n += 1; size += os.path.getsize(path)
            os.makedirs(dest, exist_ok=True)
            with open(os.path.join(dest, 'NOTE.txt'), 'w') as f:
                f.write('%s: copies that its recipe reads, made from the original (the upscales by Upscayl, the rest by earlier conversion steps),\n'
                        'under the same paths that they had in aces-sources, from %s.\n%d files, %.1f MB. Chosen because the recipe names them.\n%s'
                        % (name, ', '.join(folders), n, size / 1e6, ('Left out as over 95 MB: %s\n' % ', '.join(left)) if left else ''))
            print('%-22s %4d files %7.1f MB%s' % (name, n, size / 1e6, '  OVER 95 MB: ' + ', '.join(left) if left else ''))
    if what == 'private':
        for name, items in PRIVATE_LIST:
            if only and name not in only:
                continue
            dest = os.path.join(PRIVATE, 'aircraft', name)
            os.makedirs(dest, exist_ok=True)
            for item in items:
                src = os.path.join(SOURCES, item)
                if item.endswith(('.rar', '.zip')) and name != 'halberstadt-d3':
                    # a download that is a package: unpacked into a new folder of its own, as its files are small and the package is not
                    folder = os.path.join(dest, re.sub(r'\W+$', '', os.path.splitext(os.path.basename(item))[0]).replace(' ', '_'))
                    if os.path.exists(folder):
                        sys.exit('%s exists: not unpacking into it' % folder)
                    os.makedirs(folder)
                    subprocess.run(['bsdtar', '-xf', src, '-C', folder], check=True)
                    for dp, dn, fn in os.walk(folder):
                        for f in fn:
                            if f == '.DS_Store' or '__MACOSX' in dp:
                                os.remove(os.path.join(dp, f))
                else:
                    n, size = copy_all(src, dest)
            for big in split_big(dest):
                print('split', big)
            rec = os.path.join(DOCS, 'models-%s.txt' % name)
            if os.path.exists(rec):
                shutil.copyfile(rec, os.path.join(dest, 'RECORD.txt'))
            lic = os.path.join(DOCS, 'models-%s.license.txt' % name)
            if os.path.exists(lic):
                shutil.copyfile(lic, os.path.join(dest, 'LICENCE-NOTES.txt'))
            files = [os.path.join(dp, f) for dp, dn, fn in os.walk(dest) for f in fn]
            print('%-22s %5d files %7.1f MB, biggest %.1f MB' % (name, len(files), sum(map(os.path.getsize, files)) / 1e6, max(map(os.path.getsize, files)) / 1e6))


if __name__ == '__main__':
    main()
