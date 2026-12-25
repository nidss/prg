mergeInto(LibraryManager.library, {
  PageSay: function (k) { if (window.page) window.page.say(k); },
  PageReady: function () { if (window.page) window.page.ready(); },
  // The engine would wait for the next click before it fills the screen; the browser allows it for a moment after this one.
  PageFull: function () { var p = document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(); if (p) p.catch(function () { }); },
  PageFail: function () { if (window.page) window.page.fail(); }
});
