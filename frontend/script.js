let currentMovie = null;

async function apiRequest(url, options = {}) {
    const response = await fetch(url, options);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return response.json();
}

function getStoredMovie() {
    try {
        return JSON.parse(localStorage.getItem('currentMovie') || 'null');
    } catch {
        return null;
    }
}

function setBackLink(movie) {
    document.querySelectorAll('#backToDetail').forEach((el) => {
        if (movie?.id) el.href = `detail.html?id=${movie.id}`;
    });
}

function sourceLabel(source) {
    const map = {
        qwen: '通义千问 · 实时生成',
        'qwen-wanx': '通义万相 · 实时生成',
        aliyun: '通义万相',
    };
    return map[source] || source || '';
}

async function apiPost(url, body) {
    const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(data.error || `HTTP ${response.status}`);
    }
    return data;
}

// 首页
if (window.location.pathname.match(/index\.html$|\/$/)) {
    document.addEventListener('DOMContentLoaded', async () => {
        await loadAndRenderMovies();
        setupCategoryFilters();
        setupSearch();
        loadCorpusStatus();
    });
}

async function loadCorpusStatus() {
    const el = document.getElementById('corpusStatus');
    if (!el) return;
    try {
        const data = await apiRequest('/api/status');
        const ai = data.ai_ready ? 'AI 已就绪' : '请配置 API Key';
        el.textContent = `豆瓣片库 ${data.movie_count} 部 · ${ai}`;
    } catch {
        el.textContent = '状态加载失败';
    }
}

async function loadAndRenderMovies() {
    try {
        const movies = await apiRequest('/api/movies');
        window.allMovies = movies;
        renderMovies(movies);
    } catch (err) {
        console.error(err);
    }
}

function getPlaceholderImage(id) {
    const gradients = [
        'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)',
        'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)',
        'linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)',
        'linear-gradient(135deg, #fa709a 0%, #fee140 100%)',
        'linear-gradient(135deg, #a8edea 0%, #fed6e3 100%)',
        'linear-gradient(135deg, #ff9a9e 0%, #fecfef 100%)',
        'linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%)',
        'linear-gradient(135deg, #ff758c 0%, #ff7eb3 100%)',
        'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
    ];
    return gradients[id % gradients.length];
}

function renderMovies(movies) {
    const grid = document.getElementById('movieGrid');
    if (!grid) return;
    grid.innerHTML = movies.map(movie => {
        const gradient = getPlaceholderImage(movie.id);
        const placeholder = `data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 450'%3E%3Cdefs%3E%3ClinearGradient id='g${movie.id}' x1='0%25' y1='0%25' x2='100%25' y2='100%25'%3E%3Cstop offset='0%25' style='stop-color:%23${gradient.match(/#([0-9a-f]{6})/i)[1]}'/%3E%3Cstop offset='100%25' style='stop-color:%23${gradient.match(/#([0-9a-f]{6})/g)[1]}'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='100%25' height='100%25' fill='url(%23g${movie.id})'/%3E%3Ctext x='50%25' y='50%25' font-family='sans-serif' font-size='20' fill='white' text-anchor='middle' dominant-baseline='middle' opacity='0.8'%3E${encodeURIComponent(movie.title.slice(0, 6))}%3C/text%3E%3C/svg%3E`;
        return `
        <a href="detail.html?id=${movie.id}" class="movie-card">
            <div class="movie-poster" style="background: ${gradient}">
                <img src="/api/proxy_poster/${movie.id}" alt="${movie.title}" 
                     onload="this.style.opacity=1; this.previousElementSibling.style.display='none'"
                     onerror="this.style.opacity=1; this.previousElementSibling.style.display='none'; this.src='${placeholder}'"
                     style="opacity: 0;">
                <div class="poster-placeholder">
                    <iconify-icon icon="lucide:film" width="48" style="opacity: 0.3;"></iconify-icon>
                    <span>${movie.title.slice(0, 6)}</span>
                </div>
                <div class="rating-badge"><iconify-icon icon="lucide:star" width="12"></iconify-icon> ${movie.rating}</div>
            </div>
            <div class="movie-info">
                <div class="movie-title">${movie.title}</div>
                <div class="movie-meta">${movie.year} · ${movie.genre}</div>
            </div>
        </a>
    `}).join('');
}

function setupCategoryFilters() {
    const categoriesDiv = document.getElementById('categories');
    if (!categoriesDiv || !window.allMovies) return;
    const genres = ['全部', ...new Set(window.allMovies.map(m => m.genre))];
    categoriesDiv.innerHTML = genres.map(genre =>
        `<div class="category-chip ${genre === '全部' ? 'active' : ''}" data-genre="${genre}">${genre}</div>`
    ).join('');
    categoriesDiv.querySelectorAll('.category-chip').forEach(chip => {
        chip.addEventListener('click', () => {
            categoriesDiv.querySelectorAll('.category-chip').forEach(c => c.classList.remove('active'));
            chip.classList.add('active');
            const genre = chip.dataset.genre;
            const filtered = genre === '全部'
                ? window.allMovies
                : window.allMovies.filter(m => m.genre === genre);
            renderMovies(filtered);
        });
    });
}

function setupSearch() {
    const searchInput = document.getElementById('searchInput');
    if (!searchInput) return;
    searchInput.addEventListener('input', (e) => {
        const keyword = e.target.value.toLowerCase();
        const filtered = (window.allMovies || []).filter(m =>
            m.title.toLowerCase().includes(keyword)
        );
        renderMovies(filtered);
    });
}

// 详情页
if (window.location.pathname.includes('detail.html')) {
    document.addEventListener('DOMContentLoaded', async () => {
        const movieId = parseInt(new URLSearchParams(window.location.search).get('id'));
        if (!movieId) return;
        try {
            currentMovie = await apiRequest(`/api/movie/${movieId}`);
            localStorage.setItem('currentMovie', JSON.stringify(currentMovie));
            renderDetail(currentMovie);
        } catch (err) {
            console.error(err);
        }
        document.getElementById('posterBtn')?.addEventListener('click', () => {
            window.location.href = 'poster_result.html';
        });
        document.getElementById('reviewBtn')?.addEventListener('click', () => {
            window.location.href = 'review_result.html';
        });
        document.getElementById('taglineBtn')?.addEventListener('click', () => {
            window.location.href = 'tagline_result.html';
        });
    });
}

function renderDetail(movie) {
    document.title = `${movie.title} - CineAI`;
    const img = document.getElementById('posterImg');
    if (img) {
        const gradient = getPlaceholderImage(movie.id);
        const placeholder = `data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 450'%3E%3Cdefs%3E%3ClinearGradient id='g${movie.id}' x1='0%25' y1='0%25' x2='100%25' y2='100%25'%3E%3Cstop offset='0%25' style='stop-color:%23${gradient.match(/#([0-9a-f]{6})/i)[1]}'/%3E%3Cstop offset='100%25' style='stop-color:%23${gradient.match(/#([0-9a-f]{6})/g)[1]}'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='100%25' height='100%25' fill='url(%23g${movie.id})'/%3E%3Ctext x='50%25' y='50%25' font-family='sans-serif' font-size='20' fill='white' text-anchor='middle' dominant-baseline='middle' opacity='0.8'%3E${encodeURIComponent(movie.title.slice(0, 6))}%3C/text%3E%3C/svg%3E`;
        img.src = `/api/proxy_poster/${movie.id}`;
        img.alt = movie.title;
        img.style.opacity = '0';
        img.onload = () => { img.style.opacity = '1'; };
        img.onerror = () => { img.style.opacity = '1'; img.src = placeholder; };
    }
    document.getElementById('genreTags').innerHTML =
        `<div class="genre-tag">${movie.genre}</div>`;
    document.getElementById('movieTitle').innerText = movie.title;
    document.getElementById('movieYearLang').innerText =
        `${movie.year} · ${movie.language} · ${movie.duration} 分钟`;
    document.getElementById('rating').innerText = movie.rating;
    document.getElementById('duration').innerText = `${movie.duration} 分钟`;
    document.getElementById('language').innerText = movie.language;
    document.getElementById('director').innerText = movie.director;
    document.getElementById('stars').innerText = movie.stars;
    document.getElementById('description').innerText = movie.description;
}

// 海报页
if (window.location.pathname.includes('poster_result.html')) {
    let currentStyle = '赛博朋克';
    document.addEventListener('DOMContentLoaded', async () => {
        const movie = getStoredMovie() || { title: '星际穿越' };
        document.getElementById('posterMovieTitle').innerText = `《${movie.title}》`;
        setBackLink(movie);
        document.querySelectorAll('.style-chip').forEach(chip => {
            chip.addEventListener('click', () => {
                document.querySelectorAll('.style-chip').forEach(c => c.classList.remove('active'));
                chip.classList.add('active');
                currentStyle = chip.dataset.style;
                generatePoster(movie);
            });
        });
        document.getElementById('regeneratePosterBtn')?.addEventListener('click', () => generatePoster(movie));
        document.getElementById('savePosterBtn')?.addEventListener('click', () => {
            const img = document.getElementById('generatedPoster');
            if (!img?.src) return;
            const a = document.createElement('a');
            a.download = `${movie.title}_${currentStyle}.png`;
            a.href = img.src;
            a.click();
        });
        await generatePoster(movie);

        async function generatePoster(m) {
            const overlay = document.getElementById('loadingOverlay');
            overlay.style.display = 'flex';
            try {
                const data = await apiPost('/api/generate_poster', {
                    title: m.title,
                    style: currentStyle,
                });
                if (data.image_base64) {
                    document.getElementById('generatedPoster').src =
                        `data:image/png;base64,${data.image_base64}`;
                }
                const srcEl = document.getElementById('posterSource');
                if (srcEl) srcEl.textContent = sourceLabel(data.source);
            } catch (err) {
                alert(err.message || '生成失败');
            } finally {
                overlay.style.display = 'none';
            }
        }
    });
}

// 影评页
if (window.location.pathname.includes('review_result.html')) {
    let currentStyle = '专业影评人';
    document.addEventListener('DOMContentLoaded', async () => {
        const movie = getStoredMovie() || { title: '星际穿越' };
        document.getElementById('reviewMovieTitle').innerText = `《${movie.title}》`;
        setBackLink(movie);
        document.querySelectorAll('.style-chip').forEach(chip => {
            chip.addEventListener('click', () => {
                document.querySelectorAll('.style-chip').forEach(c => c.classList.remove('active'));
                chip.classList.add('active');
                currentStyle = chip.dataset.style;
                generateReview(movie);
            });
        });
        document.getElementById('regenerateReviewBtn')?.addEventListener('click', () => generateReview(movie));
        document.getElementById('copyReviewBtn')?.addEventListener('click', () => {
            const text = document.getElementById('reviewText').innerText;
            navigator.clipboard.writeText(text).then(() => alert('已复制影评'));
        });
        await generateReview(movie);

        async function generateReview(m) {
            const overlay = document.getElementById('loadingOverlay');
            overlay.style.display = 'flex';
            try {
                const data = await apiPost('/api/generate_review', {
                    title: m.title,
                    style: currentStyle,
                    movie_id: m.id,
                });
                if (data.review) {
                    document.getElementById('reviewText').innerText = data.review;
                    document.getElementById('reviewStyleBadge').innerText = currentStyle;
                }
                const srcEl = document.getElementById('reviewSource');
                if (srcEl) srcEl.textContent = sourceLabel(data.source);
            } catch (err) {
                alert(err.message || '生成失败');
            } finally {
                overlay.style.display = 'none';
            }
        }
    });
}

// 推荐语页
if (window.location.pathname.includes('tagline_result.html')) {
    let currentStyle = '小红书安利';
    document.addEventListener('DOMContentLoaded', async () => {
        const movie = getStoredMovie() || { title: '星际穿越' };
        document.getElementById('taglineMovieTitle').innerText = `《${movie.title}》`;
        setBackLink(movie);
        document.querySelectorAll('.style-chip').forEach(chip => {
            chip.addEventListener('click', () => {
                document.querySelectorAll('.style-chip').forEach(c => c.classList.remove('active'));
                chip.classList.add('active');
                currentStyle = chip.dataset.style;
                generateTagline(movie);
            });
        });
        document.getElementById('regenerateTaglineBtn')?.addEventListener('click', () => generateTagline(movie));
        document.getElementById('copyTaglineBtn')?.addEventListener('click', () => {
            const text = document.getElementById('taglineText').innerText;
            navigator.clipboard.writeText(text).then(() => alert('已复制推荐语'));
        });
        await generateTagline(movie);

        async function generateTagline(m) {
            const overlay = document.getElementById('loadingOverlay');
            overlay.style.display = 'flex';
            try {
                const data = await apiPost('/api/generate_tagline', {
                    title: m.title,
                    style: currentStyle,
                    movie_id: m.id,
                });
                if (data.tagline) {
                    document.getElementById('taglineText').innerText = data.tagline;
                    document.getElementById('taglineStyleBadge').innerText = currentStyle;
                }
                const srcEl = document.getElementById('taglineSource');
                if (srcEl) srcEl.textContent = sourceLabel(data.source);
            } catch (err) {
                alert(err.message || '生成失败');
            } finally {
                overlay.style.display = 'none';
            }
        }
    });
}
