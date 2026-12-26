#!/usr/bin/env python3
"""Puts the web build where GitHub Pages takes it: pages.py [build/web-Shipping/Wasm] [../public/unreal]

GitHub takes no file over 100 MB and cannot send the .br copies, so big files are packed with gzip where that helps and cut
into pieces. The page's own data cache (sw.js) joins them again: Unreal's wasm-cache.json has "parts" for that, "gz" is ours.
"""
import gzip, hashlib, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROM = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else HERE + '/../build/web-Shipping/Wasm')
TO = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else HERE + '/../../public/unreal')
PIECE, BIG = 24 << 20, 200_000
sha1 = lambda b: hashlib.sha1(b).hexdigest()


def swap(text, old, new, name):
    if text.count(old) != 1: sys.exit(f'PAGES {name}: expected once, found {text.count(old)} times: {old[:70]}')
    return text.replace(old, new)


if os.path.exists(TO):
    if not os.path.exists(TO + '/wasm-cache.json'): sys.exit(f'PAGES {TO} is not a web build: not touched')
    shutil.rmtree(TO)
os.makedirs(TO + '/parts')

files = json.load(open(FROM + '/wasm-cache.json')); cut = set()
for f in files:
    f['br'] = 0
    if f['size'] < BIG or f['url'].endswith('.js') or f.get('late'): continue
    data = open(f'{FROM}/{f["url"]}', 'rb').read()
    if len(data) != f['size'] or sha1(data) != f['sha1']: sys.exit(f'PAGES {f["url"]} is not the file of the list')
    small = gzip.compress(data, 9, mtime=0)
    if len(small) < .95 * len(data): data, f['gz'] = small, True
    f['br'] = len(data)   # what travels, for the progress bar
    f['parts'] = []
    for i in range(0, len(data), PIECE):
        piece = data[i:i + PIECE]; name = f'parts/{sha1(piece)[:16]}.bin'
        open(f'{TO}/{name}', 'wb').write(piece); f['parts'].append(dict(url=name, size=len(piece), sha1=sha1(piece)))
    cut.add(f['url'])
json.dump(files, open(TO + '/wasm-cache.json', 'w'), indent=1)

for folder, _, names in os.walk(FROM):
    for n in names:
        path = os.path.relpath(os.path.join(folder, n), FROM)
        if path in cut or n.endswith('.br') or path in ('wasm-cache.json', '_headers'): continue
        os.makedirs(os.path.dirname(f'{TO}/{path}'), exist_ok=True); shutil.copyfile(f'{FROM}/{path}', f'{TO}/{path}')

# the data cache unpacks what was packed here
p = TO + '/sw.js'; t = open(p).read()
t = swap(t, '  return new Response(stream, { status: 200 });\n}\n\n\n// A container staged as pieces',
         "  return new Response(entry.gz ? stream.pipeThrough(new DecompressionStream('gzip')) : stream, { status: 200 });\n}\n\n\n// A container staged as pieces", 'sw.js')
open(p, 'w').write(t)

# the loading screen, in Thai where the browser is, with a word about the first visit
TH = {
    'Starting...': 'กำลังเริ่ม...', 'Ready': 'พร้อมแล้ว', 'Ready: click to play': 'พร้อมแล้ว คลิกเพื่อเล่น', 'Reload': 'โหลดหน้าใหม่',
    'Checking the browser': 'ตรวจเบราว์เซอร์', 'Downloading the game': 'โหลดเกม', 'Downloading the game...': 'กำลังโหลดเกม...', 'Downloading...': 'กำลังโหลด...',
    'Finding the graphics card': 'ดูการ์ดจอ', 'Picking the settings': 'เลือกการตั้งค่า', 'Starting the engine': 'เปิดเครื่องยนต์เกม', 'Loading the level': 'สร้างเมือง', 'Ready: preparing shaders...': 'เกือบเสร็จ กำลังเตรียมแสงเงา...',
    'Starting the engine...': 'กำลังเปิดเครื่องยนต์เกม...', 'Loading the level...': 'กำลังสร้างเมือง...',
    'The game stopped.': 'เกมหยุดทำงาน', 'Download the log': 'โหลดบันทึกข้อผิดพลาด', 'Copy the link for Chrome': 'คัดลอกลิงก์ไปเปิดใน Chrome', 'Get Chrome': 'โหลด Chrome',
    'Thanks for playing': 'ขอบคุณที่เล่น', 'The game has ended.': 'จบเกมแล้ว', 'Play again': 'เล่นอีกครั้ง',
    'Turn your phone sideways to play': 'หมุนโทรศัพท์เป็นแนวนอนเพื่อเล่น', 'Click or press a key for sound': 'คลิกหรือกดปุ่มเพื่อเปิดเสียง',
    'This browser has no room to keep the game, so it downloads again on the next visit.': 'เบราว์เซอร์นี้ไม่มีที่เก็บเกม ครั้งหน้าจะต้องโหลดใหม่',
    'The first visit downloads about %s MB and can take a while. Later visits are quick.': 'ครั้งแรกโหลดราว %s MB อาจจะนานนิดนึง ครั้งต่อไปจะเร็ว',
}
wire = sum(f['br'] or f['size'] for f in files if f.get('tier') in (None, 'deferred'))
word = 'The first visit downloads about %s MB and can take a while. Later visits are quick.'
TH = {k.replace('%s', str(round(wire / 1e6))) if k == word else k: v.replace('%s', str(round(wire / 1e6))) if k == word else v for k, v in TH.items()}
open(TO + '/wasm-strings.js', 'a').write('\nwindow.ueStrings.th = ' + json.dumps(TH, ensure_ascii=False, indent=1) + ';\n')
p = TO + '/index.html'; t = open(p).read()
t = swap(t, '<div id="notice" hidden></div>', f'<div style="margin-top:6px;text-align:center;font-size:13px;opacity:.75" data-i18n>{word.replace("%s", str(round(wire / 1e6)))}</div>\n      <div id="notice" hidden></div>', 'index.html')
open(p, 'w').write(t)

sizes = [os.path.getsize(os.path.join(d, n)) for d, _, ns in os.walk(TO) for n in ns]
print(f'PAGES {len(sizes)} files, {sum(sizes) / 1e6:.1f} MB in all, biggest {max(sizes) / 1e6:.1f} MB, a first visit about {wire / 1e6:.1f} MB')
for f in sorted(files, key=lambda f: -(f['br'] or f['size']))[:8]: print(f'  {(f["br"] or f["size"]) / 1e6:6.1f} MB of {f["size"] / 1e6:6.1f}  {f["url"].split("/")[-1]}  {len(f.get("parts", []))} pieces')
