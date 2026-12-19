// Shared by the landing pages: the theme toggle. The reader's choice is kept in
// local storage (the same key the docs use) and never sent anywhere.
(function () {
  'use strict';
  var root = document.documentElement;
  function label(btn) {
    btn.setAttribute('aria-label', 'Switch to the ' + (root.getAttribute('data-theme') === 'light' ? 'dark' : 'light') + ' theme');
  }
  Array.prototype.forEach.call(document.querySelectorAll('[data-theme-toggle]'), function (btn) {
    label(btn);
    btn.addEventListener('click', function () {
      var next = root.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('theme', next); } catch (e) { /* storage refused: the choice lasts this page */ }
      Array.prototype.forEach.call(document.querySelectorAll('[data-theme-toggle]'), label);
      root.dispatchEvent(new CustomEvent('themechange', { detail: next }));
    });
  });
})();
