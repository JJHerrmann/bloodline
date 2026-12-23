(() => {
  const root = 'https://www.patreon.com';
  const roman = number => {
    if (number === 0) return '0';
    const numerals = [[1000, 'M'], [900, 'CM'], [500, 'D'], [400, 'CD'], [100, 'C'], [90, 'XC'], [50, 'L'], [40, 'XL'], [10, 'X'], [9, 'IX'], [5, 'V'], [4, 'IV'], [1, 'I']];
    let output = '', remaining = number;
    for (const [value, symbol] of numerals) while (remaining >= value) { output += symbol; remaining -= value; }
    return output;
  };
  const episodeLabel = episode => episode.number === 0 ? 'Prologue' : `Episode ${episode.number}`;
  const patreonUrl = value => !value ? 'https://go.rook.works/patreon/' : value.startsWith('http') ? value : `${root}${value}`;
  const readerUrl = episode => episode.public_url && episode.public_url !== '/read/'
    ? episode.public_url
    : `/read/garnet-shield/episode-${episode.number}/`;

  const setText = (id, value) => { const node = document.getElementById(id); if (node) node.textContent = value; };

  function render({episodes = []}) {
    const publicEpisodes = episodes.filter(episode => episode.status === 'public' || episode.website_public === true)
      .sort((a, b) => a.number - b.number);
    const advance = episodes.filter(episode => episode.status === 'advance' && !episode.website_public)
      .sort((a, b) => b.number - a.number)[0];
    const section = document.getElementById('advance-section');
    if (section) section.hidden = !advance;
    if (advance) {
      setText('current-number', roman(advance.number));
      setText('current-title', advance.title || episodeLabel(advance));
      const link = document.getElementById('current-link');
      if (link) link.href = patreonUrl(advance.patreon_url);
    }

    const archive = document.getElementById('archive-list');
    if (archive && publicEpisodes.length) {
      archive.replaceChildren(...publicEpisodes.slice(-4).reverse().map(episode => {
        const item = document.createElement('li');
        const numeral = document.createElement('span'); numeral.textContent = roman(episode.number);
        const title = document.createElement('strong');
        const link = document.createElement('a'); link.href = readerUrl(episode); link.textContent = episode.title || episodeLabel(episode);
        title.append(link);
        item.append(numeral, title);
        return item;
      }));
    }
  }

  fetch('/content/publication.json', {cache: 'no-store'}).then(response => {
    if (!response.ok) throw new Error('Release ledger unavailable');
    return response.json();
  }).then(render).catch(() => {});
})();
