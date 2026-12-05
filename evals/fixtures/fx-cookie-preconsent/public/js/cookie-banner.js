(function () {
  var banner = document.getElementById('cookie-banner');
  if (localStorage.getItem('cookie_consent') !== 'accepted') {
    banner.hidden = false;
  }
  document.getElementById('cookie-accept').addEventListener('click', function () {
    localStorage.setItem('cookie_consent', 'accepted');
    banner.hidden = true;
  });
})();
