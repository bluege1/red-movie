"""
爬取豆瓣短评并写入 data/douban_reviews.csv。
若网络受限，会写入内置种子数据，保证影评引擎可运行。
用法: python crawl_douban.py
"""
import csv
import os
import random
import re
import time

import requests
from bs4 import BeautifulSoup

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
OUTPUT = os.path.join(DATA_DIR, 'douban_reviews.csv')

# 片名 -> 豆瓣 subject id（课程演示用固定映射）
DOUBAN_SUBJECTS = {
    '星际穿越': '1889243',
    '盗梦空间': '3541415',
    '沙丘2': '35280665',
    '蜘蛛侠:纵横宇宙': '35183393',
    '奥本海默': '35588177',
    '瞬息全宇宙': '34949767',
    '过往人生': '34963300',
    '苍鹭与少年': '36283000',
}

HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    ),
    'Accept-Language': 'zh-CN,zh;q=0.9',
}

SEED_REVIEWS = [
    ('星际穿越', '9', '诺兰把父女情放在宇宙尺度下，最后五维书架那场戏直接破防。'),
    ('星际穿越', '8', '硬科幻设定很顶，但中间节奏略拖，不过汉斯季默的配乐值回票价。'),
    ('盗梦空间', '10', '多层梦境嵌套太烧脑了，二刷才看懂陀螺到底停没停。'),
    ('盗梦空间', '9', '商业片里少见的结构实验，每个角色都有存在理由。'),
    ('沙丘2', '8', '视效史诗感拉满，政治线比第一部清晰多了。'),
    ('蜘蛛侠:纵横宇宙', '9', '画风炸裂，每一帧都想截图当壁纸。'),
    ('奥本海默', '9', '黑白与彩色切换有力量，原子弹试爆那段屏住呼吸。'),
    ('瞬息全宇宙', '8', '脑洞大开又催泪，杨紫琼演技封神。'),
    ('过往人生', '9', '克制而细腻，重逢戏看得心里发酸。'),
    ('苍鹭与少年', '8', '宫崎骏的告别作，隐喻很多，需要慢慢品。'),
]


def fetch_comments(subject_id: str, movie_title: str, max_pages: int = 2) -> list:
    rows = []
    for page in range(max_pages):
        start = page * 20
        url = f'https://movie.douban.com/subject/{subject_id}/comments'
        params = {'start': start, 'limit': 20, 'status': 'P', 'sort': 'new_score'}
        try:
            resp = requests.get(url, params=params, headers=HEADERS, timeout=12)
            if resp.status_code != 200:
                break
            soup = BeautifulSoup(resp.text, 'html.parser')
            for item in soup.select('.comment-item'):
                content_el = item.select_one('.short')
                rating_el = item.select_one('.rating')
                if not content_el:
                    continue
                content = content_el.get_text(strip=True)
                rating = ''
                if rating_el:
                    m = re.search(r'(\d+)', rating_el.get('class', [''])[0] if rating_el else '')
                    if m:
                        rating = m.group(1)
                if len(content) >= 6:
                    rows.append({
                        'movie_title': movie_title,
                        'rating': rating,
                        'content': content,
                        'source': 'douban',
                    })
            time.sleep(random.uniform(1.2, 2.5))
        except Exception as e:
            print(f'  抓取失败 {movie_title} p{page}: {e}')
            break
    return rows


def write_csv(rows: list):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(OUTPUT, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(
            f, fieldnames=['movie_title', 'rating', 'content', 'source']
        )
        writer.writeheader()
        writer.writerows(rows)


def main():
    all_rows = []
    print('开始爬取豆瓣短评…')
    for title, sid in DOUBAN_SUBJECTS.items():
        print(f'  {title} ({sid})')
        part = fetch_comments(sid, title)
        print(f'    获得 {len(part)} 条')
        all_rows.extend(part)

    if len(all_rows) < 5:
        print('网络爬取条数不足，使用内置种子评论。')
        all_rows = [
            {
                'movie_title': t,
                'rating': r,
                'content': c,
                'source': 'seed',
            }
            for t, r, c in SEED_REVIEWS
        ]

    write_csv(all_rows)
    print(f'已写入 {len(all_rows)} 条 -> {OUTPUT}')


if __name__ == '__main__':
    main()
