document.querySelectorAll('[data-reveal]').forEach(function (el) {
  el.classList.add('is-in');
  el.removeAttribute('data-reveal');
  el.style.opacity = '1';
  el.style.transform = 'none';
  el.style.transitionDelay = '0ms';
});
document.querySelectorAll('img[loading="lazy"]').forEach(function (img) {
  img.setAttribute('loading', 'eager');
  img.src = img.getAttribute('src') + '?shot=1';
});
