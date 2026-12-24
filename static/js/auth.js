window.addEventListener('DOMContentLoaded', () => {
  requestAnimationFrame(() => document.body.classList.add('site-loaded'));
});

const menuButton = document.querySelector('.chat');
const hero = document.querySelector('.hero');
if (menuButton && hero) {
  menuButton.addEventListener('click', () => {
    const isOpen = hero.classList.toggle('menu-open');
    menuButton.setAttribute('aria-expanded', String(isOpen));
  });
  document.querySelectorAll('.mobile-menu a').forEach(link => {
    link.addEventListener('click', () => {
      hero.classList.remove('menu-open');
      menuButton.setAttribute('aria-expanded', 'false');
    });
  });
}

document.querySelectorAll('[data-password-toggle]').forEach(button => {
  button.addEventListener('click', () => {
    const input = document.getElementById(button.getAttribute('aria-controls'));
    const isVisible = input.type === 'text';
    input.type = isVisible ? 'password' : 'text';
    button.setAttribute('aria-pressed', String(!isVisible));
    button.setAttribute('aria-label', isVisible ? 'Show password' : 'Hide password');
  });
});
