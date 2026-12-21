(() => {
  const root = document.documentElement;
  const key = 'bloodline:reader-theme';
  const apply = theme => { root.dataset.theme = theme; };
  try { apply(localStorage.getItem(key) === 'light' ? 'light' : 'dark'); }
  catch { apply('dark'); }
  document.addEventListener('DOMContentLoaded', () => {
    const button = document.querySelector('.retro-nav [data-theme]');
    if (!button) return;
    const sync = () => { button.textContent = root.dataset.theme === 'dark' ? 'Light mode' : 'Dark mode'; };
    sync();
    button.hidden = false;
    button.addEventListener('click', () => {
      apply(root.dataset.theme === 'dark' ? 'light' : 'dark');
      try { localStorage.setItem(key, root.dataset.theme); } catch {}
      sync();
    });
  });
})();
