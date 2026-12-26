// The page's own strings in other languages. A project replaces this file through its Build/Wasm/Template
// (or the engine adds languages here): one table per language tag, lower case, the English text as the key. The page picks
// navigator.language ("fr-ca"), then its first part ("fr"); a missing entry stays English. Keys are the exact English
// strings in index.html (data-i18n elements), wasm-play.js, wasm-gate.js and wasm-loader.js.
//   window.ueStrings.fr = { 'Downloading the game': 'Telechargement du jeu', 'Ready': 'Pret' };
// The error cards' texts are keys too (wasm-play.js errorCards, errorTitles), for example the card of a download the connection
// broke (kind 'network', UE-411928):
//   'The connection was lost.'
//   'The connection to the game server was lost while the game was downloading. Reload to continue the download.'
// A key with %s keeps it in its translation: the page fills it in after the lookup, in order (the stop card's file line,
// wasm-play.js fileProblemText: 'A file of the game is missing (or incomplete) on this site: %s. Upload it again.' gets the file's
// path and why, e.g. "MyGame/Content/Paks/pakchunk0-Wasm.ucas (HTTP 404)"; '%s of %s bytes' the bytes the host sent and the list's)
window.ueStrings = window.ueStrings || {};

window.ueStrings.th = {
 "Starting...": "กำลังเริ่ม...",
 "Ready": "พร้อมแล้ว",
 "Ready: click to play": "พร้อมแล้ว คลิกเพื่อเล่น",
 "Reload": "โหลดหน้าใหม่",
 "Checking the browser": "ตรวจเบราว์เซอร์",
 "Downloading the game": "โหลดเกม",
 "Downloading the game...": "กำลังโหลดเกม...",
 "Downloading...": "กำลังโหลด...",
 "Finding the graphics card": "ดูการ์ดจอ",
 "Picking the settings": "เลือกการตั้งค่า",
 "Starting the engine": "เปิดเครื่องยนต์เกม",
 "Loading the level": "สร้างเมือง",
 "Ready: preparing shaders...": "เกือบเสร็จ กำลังเตรียมแสงเงา...",
 "Starting the engine...": "กำลังเปิดเครื่องยนต์เกม...",
 "Loading the level...": "กำลังสร้างเมือง...",
 "The game stopped.": "เกมหยุดทำงาน",
 "Download the log": "โหลดบันทึกข้อผิดพลาด",
 "Copy the link for Chrome": "คัดลอกลิงก์ไปเปิดใน Chrome",
 "Get Chrome": "โหลด Chrome",
 "Thanks for playing": "ขอบคุณที่เล่น",
 "The game has ended.": "จบเกมแล้ว",
 "Play again": "เล่นอีกครั้ง",
 "Turn your phone sideways to play": "หมุนโทรศัพท์เป็นแนวนอนเพื่อเล่น",
 "Click or press a key for sound": "คลิกหรือกดปุ่มเพื่อเปิดเสียง",
 "This browser has no room to keep the game, so it downloads again on the next visit.": "เบราว์เซอร์นี้ไม่มีที่เก็บเกม ครั้งหน้าจะต้องโหลดใหม่",
 "The first visit downloads about 99 MB and can take a while. Later visits are quick.": "ครั้งแรกโหลดราว 99 MB อาจจะนานนิดนึง ครั้งต่อไปจะเร็ว"
};
