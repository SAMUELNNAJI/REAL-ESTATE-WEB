(() => {
  const loader = document.querySelector('[data-page-loader]');
  if (!loader) return;

  const root = document.documentElement;
  const minimumVisibleTime = 1800;
  let shownAt = performance.now();
  let hideTimer;

  const showLoader = () => {
    window.clearTimeout(hideTimer);
    root.classList.add('page-loader-pending');
    shownAt = performance.now();
    loader.classList.add('is-visible');
    loader.setAttribute('aria-hidden', 'false');
  };

  const hideLoader = () => {
    const remainingTime = Math.max(0, minimumVisibleTime - (performance.now() - shownAt));
    window.clearTimeout(hideTimer);
    hideTimer = window.setTimeout(() => {
      loader.classList.remove('is-visible');
      root.classList.remove('page-loader-pending');
      loader.setAttribute('aria-hidden', 'true');
    }, remainingTime);
  };

  showLoader();
  window.addEventListener('load', hideLoader, { once: true });
  window.addEventListener('pageshow', event => {
    if (event.persisted) hideLoader();
  });
  window.setTimeout(hideLoader, 10000);

  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    if (!(event.target instanceof Element)) return;

    const link = event.target.closest('a[href]');
    if (!link || link.hasAttribute('download') || (link.target && link.target !== '_self')) return;

    const destination = new URL(link.href, window.location.href);
    const current = new URL(window.location.href);
    if (destination.origin !== current.origin) return;
    if (destination.pathname === current.pathname && destination.search === current.search) return;

    showLoader();
  });
})();
