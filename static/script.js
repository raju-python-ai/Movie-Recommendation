document.getElementById('searchBtn').addEventListener('click', getRecommendations);
document.getElementById('movieInput').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') getRecommendations();
});

async function getRecommendations() {
  const q = document.getElementById('movieInput').value.trim();
  const msg = document.getElementById('message');
  const area = document.getElementById('resultArea');
  const list = document.getElementById('recommendations');
  const matchedTitleEl = document.getElementById('matchedTitle');

  msg.textContent = '';
  list.innerHTML = '';
  area.classList.add('hidden');

  if (!q) {
    msg.textContent = 'Please enter a movie title.';
    return;
  }

  try {
    const resp = await fetch(`/recommend?movie=${encodeURIComponent(q)}`);
    if (!resp.ok) {
      const err = await resp.json();
      msg.textContent = err.message || 'Movie not found. Try a different title.';
      return;
    }
    const data = await resp.json();
    matchedTitleEl.textContent = data.matched_title;
    data.recommendations.forEach(item => {
      const li = document.createElement('li');
      li.innerHTML = `<strong>${item.title}</strong> — <small>${item.genres}</small>`;
      list.appendChild(li);
    });
    area.classList.remove('hidden');
  } catch (e) {
    console.error(e);
    msg.textContent = 'There was an error communicating with the server.';
  }
}
