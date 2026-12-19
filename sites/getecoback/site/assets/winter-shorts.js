document.addEventListener('click', event => {
  const button = event.target.closest('button[data-short]');
  if (!button || !/^[\w-]{11}$/.test(button.dataset.short)) return;
  const card = button.closest('article');
  const playerBox = button.closest('.short-player');
  const player = document.createElement('iframe');
  player.src = 'https://www.youtube-nocookie.com/embed/' + button.dataset.short + '?autoplay=1&rel=0';
  player.title = (card && card.querySelector('h3') ? card.querySelector('h3').textContent : 'EcoBack Kurzvideo');
  player.referrerPolicy = 'strict-origin-when-cross-origin';
  player.allow = 'autoplay; encrypted-media; picture-in-picture';
  player.allowFullscreen = true;
  player.tabIndex = 0;
  if (card) card.classList.add('is-playing');
  if (playerBox) playerBox.classList.add('is-playing');
  button.replaceWith(player);
  if (event.detail === 0) player.focus({preventScroll:true});
});
