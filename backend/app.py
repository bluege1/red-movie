import csv
import os
import io

import requests
from flask import Flask, jsonify, request, send_from_directory, send_file
from flask_cors import CORS

from services.ai_service import AIServiceError, generate_review, generate_tagline
from services.poster_service import generate_poster
from services.review_engine import load_douban_reviews

app = Flask(__name__, static_folder='../frontend')
CORS(app)

BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, 'data')
POSTER_CACHE_DIR = os.path.join(BASE_DIR, 'poster_cache')
os.makedirs(POSTER_CACHE_DIR, exist_ok=True)


def _load_dotenv():
    env_path = os.path.join(BASE_DIR, '.env')
    if not os.path.isfile(env_path):
        return
    with open(env_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, _, val = line.partition('=')
            key, val = key.strip(), val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val


_load_dotenv()


def load_movies():
    movies = []
    csv_path = os.path.join(DATA_DIR, 'movies.csv')
    if not os.path.exists(csv_path):
        return movies
    with open(csv_path, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            row['id'] = int(row['id'])
            row['year'] = int(row['year'])
            row['rating'] = float(row['rating'])
            try:
                row['duration'] = int(row.get('duration') or 120)
            except ValueError:
                row['duration'] = 120
            movies.append(row)
    return movies


def get_movie_by_id(movie_id: int):
    return next((m for m in load_movies() if m['id'] == movie_id), None)


def get_movie_by_title(title: str):
    return next((m for m in load_movies() if m['title'] == title), None)


@app.errorhandler(AIServiceError)
def handle_ai_error(err):
    return jsonify({'error': str(err)}), 503


@app.route('/api/movies', methods=['GET'])
def api_movies():
    return jsonify(load_movies())


@app.route('/api/movie/<int:movie_id>', methods=['GET'])
def api_movie(movie_id):
    movie = get_movie_by_id(movie_id)
    if movie:
        return jsonify(movie)
    return jsonify({'error': 'Movie not found'}), 404


@app.route('/api/status', methods=['GET'])
def api_status():
    movies = load_movies()
    reviews = load_douban_reviews()
    has_key = bool(os.environ.get('DASHSCOPE_API_KEY', '').strip())
    return jsonify({
        'movie_count': len(movies),
        'douban_review_count': len(reviews),
        'ai_ready': has_key,
        'text_model': 'qwen-max',
        'image_model': 'wanx-v1',
    })


@app.route('/api/corpus/status', methods=['GET'])
def api_corpus_status():
    return api_status()


@app.route('/api/generate_poster', methods=['POST'])
def api_generate_poster():
    data = request.json or {}
    title = data.get('title')
    style = data.get('style', '赛博朋克')
    if not title:
        return jsonify({'error': 'Missing title'}), 400
    return jsonify(generate_poster(title, style))


@app.route('/api/generate_review', methods=['POST'])
def api_generate_review():
    data = request.json or {}
    title = data.get('title')
    style = data.get('style', '专业影评人')
    movie_id = data.get('movie_id')
    if not title:
        return jsonify({'error': 'Missing title'}), 400
    meta = get_movie_by_id(movie_id) if movie_id else get_movie_by_title(title)
    return jsonify(generate_review(title, style, meta))


@app.route('/api/generate_tagline', methods=['POST'])
def api_generate_tagline():
    data = request.json or {}
    title = data.get('title')
    style = data.get('style', '小红书安利')
    movie_id = data.get('movie_id')
    if not title:
        return jsonify({'error': 'Missing title'}), 400
    meta = get_movie_by_id(movie_id) if movie_id else get_movie_by_title(title)
    return jsonify(generate_tagline(title, style, meta))


IMAGE_MAGIC_BYTES = [
    b'\xff\xd8\xff',
    b'\x89PNG',
    b'GIF8',
    b'RIFF',
    b'BM',
]

GRADIENTS = [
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
]


def is_valid_image(content):
    if len(content) < 10:
        return False
    for magic in IMAGE_MAGIC_BYTES:
        if content.startswith(magic):
            return True
    return False


def get_poster_cache_path(movie_id):
    return os.path.join(POSTER_CACHE_DIR, f'{movie_id}.jpg')


def download_poster_to_cache(movie):
    cache_path = get_poster_cache_path(movie['id'])
    if os.path.exists(cache_path):
        return cache_path

    url = movie.get('poster_url')
    if not url:
        return None

    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://movie.douban.com/',
            'Accept': 'image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
        }
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code == 200 and len(response.content) > 100:
            if is_valid_image(response.content):
                with open(cache_path, 'wb') as f:
                    f.write(response.content)
                return cache_path
    except Exception:
        pass

    return None


def generate_svg_placeholder(movie):
    gradient = GRADIENTS[movie['id'] % len(GRADIENTS)]
    title = movie['title'][:6]
    rating = movie.get('rating', 0)
    year = movie.get('year', '')

    svg_content = f'''
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 450">
  <defs>
    <linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#{gradient.split('#')[1][:6]}"/>
      <stop offset="100%" style="stop-color:#{gradient.split('#')[2][:6]}"/>
    </linearGradient>
  </defs>
  <rect width="100%" height="100%" fill="url(#grad)"/>
  <text x="50%" y="35%" font-family="sans-serif" font-size="24" fill="white" text-anchor="middle" dominant-baseline="middle" opacity="0.9">{title}</text>
  <text x="50%" y="50%" font-family="sans-serif" font-size="16" fill="white" text-anchor="middle" dominant-baseline="middle" opacity="0.7">{year}</text>
  <text x="50%" y="65%" font-family="sans-serif" font-size="20" fill="white" text-anchor="middle" dominant-baseline="middle" opacity="0.8">★ {rating}</text>
</svg>
    '''
    return svg_content.strip()


@app.route('/api/proxy_poster/<int:movie_id>')
def proxy_poster(movie_id):
    movie = get_movie_by_id(movie_id)
    if not movie:
        return '', 404

    cache_path = download_poster_to_cache(movie)
    if cache_path:
        return send_file(cache_path, mimetype='image/jpeg')

    svg_content = generate_svg_placeholder(movie)
    return send_file(io.BytesIO(svg_content.encode('utf-8')), mimetype='image/svg+xml')


@app.route('/')
@app.route('/<path:path>')
def serve_frontend(path='index.html'):
    return send_from_directory(app.static_folder, path)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
