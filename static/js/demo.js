const filter = document.querySelector('#symbol-filter');
filter?.addEventListener('change', () => {
  document.querySelectorAll('[data-symbol]').forEach(card => {
    card.hidden = filter.value !== 'all' && card.dataset.symbol !== filter.value;
  });
});
const theme = document.querySelector('#light');
try {
  if (theme) theme.checked = localStorage.getItem('smartfinance-light') === 'true';
  theme?.addEventListener('change', () => localStorage.setItem('smartfinance-light', String(theme.checked)));
} catch {
  // The theme control still works when persistent browser storage is disabled.
}
