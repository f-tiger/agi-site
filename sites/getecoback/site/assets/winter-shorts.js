document.addEventListener('click', event => {
  const button = event.target.closest('button[data-short]');
  if (!button || !/^[\w-]{11}$/.test(button.dataset.short)) return;
  const player = document.createElement('iframe');
  player.src = 'https://www.youtube-nocookie.com/embed/' + button.dataset.short + '?autoplay=1&rel=0';
  player.title = button.closest('article').querySelector('h3').textContent;
  player.referrerPolicy = 'strict-origin-when-cross-origin';
  player.allow = 'autoplay; encrypted-media; picture-in-picture';
  player.allowFullscreen = true;
  player.tabIndex = 0;
  button.replaceWith(player);
  if (event.detail === 0) player.focus({preventScroll:true});
});
