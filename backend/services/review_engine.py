"""基于豆瓣评论语料的影评 / 推荐语生成（检索 + 风格化改写）。"""
from __future__ import annotations

import csv
import os
import random
import re
from typing import Optional

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
DOUBAN_CSV = os.path.join(DATA_DIR, 'douban_reviews.csv')

STYLES = ('专业影评人', '幽默吐槽', '小红书安利')

STYLE_PREFIX = {
    '专业影评人': '从叙事结构、镜头语言与主题表达来看，',
    '幽默吐槽': '说实话，',
    '小红书安利': '姐妹们冲！',
}

STYLE_SUFFIX = {
    '专业影评人': ' 整体完成度较高，值得在大银幕上重温。',
    '幽默吐槽': ' 反正我看完是又懵又爽，你们自己品。',
    '小红书安利': ' 不看真的会后悔！🎬✨ #必看',
}


def _normalize_title(title: str) -> str:
    return re.sub(r'[\s:：·\-]', '', title or '').lower()


def load_douban_reviews():
    rows = []
    if os.path.exists(DOUBAN_CSV):
        with open(DOUBAN_CSV, 'r', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                if row.get('content', '').strip():
                    rows.append(row)
    return rows


def _match_movie_reviews(title: str, corpus: list) -> list:
    key = _normalize_title(title)
    matched = [
        r for r in corpus
        if key in _normalize_title(r.get('movie_title', ''))
        or _normalize_title(r.get('movie_title', '')) in key
    ]
    if matched:
        return matched
    return corpus if corpus else []


def _pick_sentences(text: str, max_parts: int = 2) -> list:
    parts = re.split(r'[。！？\n]+', text)
    parts = [p.strip() for p in parts if len(p.strip()) >= 8]
    if not parts:
        return [text[:120]] if text else []
    random.shuffle(parts)
    return parts[:max_parts]


def _style_transform(sentences: list, style: str, movie_title: str) -> str:
    body = '。'.join(sentences)
    if not body.endswith(('。', '！', '？', '…')):
        body += '。'

    if style == '幽默吐槽':
        body = body.replace('非常', '还挺').replace('深刻', '有点意思')
        if '?' not in body and '？' not in body:
            body += f' 所以《{movie_title}》到底想表达啥，有人能给我翻译一下吗？'
    elif style == '小红书安利':
        if '！' not in body:
            body = body.rstrip('。') + '！'
        body = body.replace('电影', '这部影片').replace('推荐', '强推')
        if '✨' not in body:
            body = '✨' + body
    return body


def generate_review(movie_title: str, style: str, movie_meta: Optional[dict] = None) -> dict:
    style = style if style in STYLES else STYLES[0]
    corpus = load_douban_reviews()
    pool = _match_movie_reviews(movie_title, corpus)

    if pool:
        sample = random.choice(pool)
        sentences = _pick_sentences(sample['content'], 2)
        source = 'douban'
    else:
        meta = movie_meta or {}
        desc = meta.get('description', '这是一部值得讨论的作品。')
        sentences = _pick_sentences(desc, 1)
        source = 'fallback'

    body = _style_transform(sentences, style, movie_title)
    prefix = STYLE_PREFIX.get(style, '')
    suffix = STYLE_SUFFIX.get(style, '')
    text = f'{prefix}{body}{suffix}'

    if style == '专业影评人' and movie_meta:
        director = movie_meta.get('director', '')
        if director and director not in text:
            text = f'导演{director}在本片中延续了其一贯的作者性表达。' + text

    return {
        'review': text[:500],
        'source': source,
        'style': style,
    }


def generate_tagline(movie_title: str, style: str, movie_meta: Optional[dict] = None) -> dict:
    style = style if style in STYLES else STYLES[0]
    meta = movie_meta or {}
    rating = meta.get('rating', '')
    genre = meta.get('genre', '电影')

    templates = {
        '专业影评人': [
            f'《{movie_title}》以扎实的{genre}叙事，呈现了一部值得细细品味的作品。',
            f'在{genre}类型中，《{movie_title}》用克制而有力的表达，完成了对主题的深入探讨。',
        ],
        '幽默吐槽': [
            f'《{movie_title}》：你以为看的是{genre}，其实看的是人生（和彩蛋）。',
            f'友情提示：看《{movie_title}》前别喝水，别问为什么。',
        ],
        '小红书安利': [
            f'🔥《{movie_title}》也太好看了吧！{genre}党必冲！',
            f'✨谁还没看《{movie_title}》！评分{rating}不是吹的！',
        ],
    }
    type_str = genre
    lines = templates.get(style, templates['专业影评人'])
    tagline = random.choice(lines)

    corpus = load_douban_reviews()
    pool = _match_movie_reviews(movie_title, corpus)
    if pool:
        snippet = _pick_sentences(random.choice(pool)['content'], 1)[0]
        short = snippet[:36] + ('…' if len(snippet) > 36 else '')
        if style == '小红书安利':
            tagline = f'✨{short} —— 《{movie_title}》'
        elif style == '幽默吐槽':
            tagline = f'网友：{short}（看完《{movie_title}》我悟了）'
        else:
            tagline = f'观众热议：「{short}」—— 《{movie_title}》'

    return {'tagline': tagline[:80], 'style': style, 'source': 'douban' if pool else 'template'}
