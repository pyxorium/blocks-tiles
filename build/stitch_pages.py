"""Building together's page code, held once (Mandala Blocks gets building together, MT1: one source, stitched in).

Usage: python3 -I stitch_pages.py [--check]
  Each blocks tile's page is kept as page*/tile-host.src.js with one marker line where section 6 goes; this writes
  page*/tile-host.js with build/together.js put in place of the marker, byte for byte. make_tile.py, the test pages and
  the checks go on using page*/tile-host.js.
  --check   write nothing; exit 1 if any page*/tile-host.js isn't what stitching would make (run before committing)
Every blocks tile from now on builds together, so a new tile's page gets the marker too and a line in PAGES.
The text is read and written as bytes (LF line ends), so a stitched page matches its published copy exactly."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MARK = b'  // @@ together.js @@ (build/together.js is stitched in here by build/stitch_pages.py)\n'
PAGES = ['page', 'page-mandala', 'page-dango']

def stitched(page):
    src = open(os.path.join(HERE, page, 'tile-host.src.js'), 'rb').read()
    if src.count(MARK) != 1: raise SystemExit(f'{page}/tile-host.src.js: the marker line must be there exactly once')
    return src.replace(MARK, open(os.path.join(HERE, 'together.js'), 'rb').read())

def main():
    check = '--check' in sys.argv[1:]
    bad = 0
    for page in PAGES:
        out = os.path.join(HERE, page, 'tile-host.js')
        new = stitched(page)
        old = open(out, 'rb').read() if os.path.exists(out) else None
        if check:
            same = old == new
            print(f'{"ok  " if same else "DIFF"} {page}/tile-host.js')
            bad += 0 if same else 1
        elif old != new:
            with open(out, 'wb') as f: f.write(new)
            print(f'wrote {page}/tile-host.js ({len(new)} bytes)')
        else:
            print(f'same  {page}/tile-host.js')
    sys.exit(1 if bad else 0)

if __name__ == '__main__':
    main()
