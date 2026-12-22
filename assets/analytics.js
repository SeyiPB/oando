(function () {
  window.va = window.va || function () {
    (window.vaq = window.vaq || []).push(arguments);
  };

  window.oandoTrack = function (name, data) {
    const event = { name: name };
    if (data && Object.keys(data).length) event.data = data;
    window.va('event', event);
  };

  document.addEventListener('click', function (event) {
    const link = event.target.closest('a');
    if (!link) return;

    const rawHref = link.getAttribute('href') || '';
    if (rawHref === 'https://calendar.app.google/xSq2QupS3bH6f2ah8') {
      window.oandoTrack('calendar_click', { source: window.location.pathname });
      return;
    }

    if (rawHref === '/membership' || rawHref === '/apply') {
      window.oandoTrack('membership_cta_click', {
        source: window.location.pathname,
        destination: rawHref
      });
    }
  });
})();
