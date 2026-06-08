"""
从豆瓣 Top250 拉取电影信息写入 data/movies.csv（默认至少 60 部）。
用法: python crawl_douban_movies.py [--limit 60]
"""
import argparse
import csv
import os
import random
import re
import time

import requests
from bs4 import BeautifulSoup

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
OUTPUT = os.path.join(DATA_DIR, 'movies.csv')

HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    ),
    'Accept-Language': 'zh-CN,zh;q=0.9',
    'Referer': 'https://movie.douban.com/top250',
}

# 网络失败时的备用片单（豆瓣 Top250 常见条目）
FALLBACK_MOVIES = [
    ('肖申克的救赎', 1994, '剧情', 9.7, 142, '英语', '弗兰克·德拉邦特', '蒂姆·罗宾斯,摩根·弗里曼', '希望让人自由。', '1292052'),
    ('霸王别姬', 1993, '剧情', 9.6, 171, '汉语', '陈凯歌', '张国荣,张丰毅,巩俐', '风华绝代。', '1291546'),
    ('泰坦尼克号', 1997, '爱情', 9.5, 194, '英语', '詹姆斯·卡梅隆', '莱昂纳多·迪卡普里奥,凯特·温斯莱特', '失去的才是永恒的。', '1292722'),
    ('阿甘正传', 1994, '剧情', 9.5, 142, '英语', '罗伯特·泽米吉斯', '汤姆·汉克斯', '一部美国近现代史。', '1292720'),
    ('千与千寻', 2001, '动画', 9.4, 125, '日语', '宫崎骏', '柊瑠美,入野自由', '最好的宫崎骏，最好的久石让。', '1291561'),
    ('美丽人生', 1997, '剧情', 9.5, 116, '意大利语', '罗伯托·贝尼尼', '罗伯托·贝尼尼', '最美的谎言。', '1292063'),
    ('星际穿越', 2014, '科幻', 9.4, 169, '英语', '克里斯托弗·诺兰', '马修·麦康纳,安妮·海瑟薇', '爱是一种力量。', '1889243'),
    ('这个杀手不太冷', 1994, '动作', 9.4, 110, '英语', '吕克·贝松', '让·雷诺,娜塔莉·波特曼', '怪蜀黍和小萝莉不得不说的故事。', '1295644'),
    ('盗梦空间', 2010, '科幻', 9.4, 148, '英语', '克里斯托弗·诺兰', '莱昂纳多·迪卡普里奥', '诺兰给了我们一场无法盗取的梦。', '3541415'),
    ('楚门的世界', 1998, '剧情', 9.4, 103, '英语', '彼得·威尔', '金·凯瑞', '如果再也不能见到你，祝你早安，午安，晚安。', '1292064'),
    ('辛德勒的名单', 1993, '历史', 9.5, 195, '英语', '史蒂文·斯皮尔伯格', '连姆·尼森', '拯救一个人，就是拯救整个世界。', '1295124'),
    ('忠犬八公的故事', 2009, '剧情', 9.4, 93, '英语', '拉斯·霍尔斯道姆', '理查·基尔', '永远都不能忘记你所爱的人。', '3011091'),
    ('海上钢琴师', 1998, '剧情', 9.3, 165, '英语', '朱塞佩·托纳多雷', '蒂姆·罗斯', '每个人都要走一条自己坚定了的路。', '1292001'),
    ('疯狂动物城', 2016, '动画', 9.2, 109, '英语', '拜伦·霍华德', '金妮弗·古德温', '迪士尼给我们营造的乌托邦。', '25662329'),
    ('三傻大闹宝莱坞', 2009, '喜剧', 9.2, 171, '印地语', '拉吉库马尔·希拉尼', '阿米尔·汗', '英俊版憨豆。', '3793023'),
    ('机器人总动员', 2008, '动画', 9.3, 98, '英语', '安德鲁·斯坦顿', '本·贝尔特', '小瓦力，大人生。', '2131459'),
    ('放牛班的春天', 2004, '剧情', 9.3, 97, '法语', '克里斯托夫·巴拉蒂', '让-巴蒂斯特·莫尼耶', '天籁一般的童声。', '1291549'),
    ('无间道', 2002, '犯罪', 9.3, 101, '粤语', '刘伟强', '刘德华,梁朝伟', '香港电影史上永不过时的杰作。', '1307910'),
    ('控方证人', 1957, '悬疑', 9.6, 116, '英语', '比利·怀尔德', '泰隆·鲍华', '比利·怀德满分作品。', '1296141'),
    ('大话西游之大圣娶亲', 1995, '喜剧', 9.2, 95, '粤语', '刘镇伟', '周星驰,朱茵', '一生所爱。', '1292213'),
    ('熔炉', 2011, '剧情', 9.3, 125, '韩语', '黄东赫', '孔刘', '我们一路奋战，不是为了改变世界。', '5912992'),
    ('触不可及', 2011, '剧情', 9.3, 112, '法语', '奥利维·那卡什', '弗朗索瓦·克鲁塞', '满满温情的高雅喜剧。', '6786002'),
    ('寻梦环游记', 2017, '动画', 9.1, 105, '英语', '李·昂克里奇', '安东尼·冈萨雷斯', '死亡不是真的逝去。', '20495023'),
    ('教父', 1972, '犯罪', 9.3, 175, '英语', '弗朗西斯·福特·科波拉', '马龙·白兰度', '千万不要记恨你的对手。', '1291841'),
    ('当幸福来敲门', 2006, '剧情', 9.1, 117, '英语', '加布里尔·穆奇诺', '威尔·史密斯', '平民励志片。', '1849031'),
    ('龙猫', 1988, '动画', 9.2, 86, '日语', '宫崎骏', '日高法子', '人人心中都有个龙猫。', '1291560'),
    ('怦然心动', 2010, '爱情', 9.1, 90, '英语', '罗伯·莱纳', '玛德琳·卡罗尔', '真正的幸福是来自内心深处。', '3319755'),
    ('乱世佳人', 1939, '爱情', 9.3, 238, '英语', '维克多·弗莱明', '费雯·丽', 'Tomorrow is another day.', '1300267'),
    ('罗马假日', 1953, '爱情', 9.1, 118, '英语', '威廉·惠勒', '奥黛丽·赫本', '爱情哪怕只有一天。', '1293839'),
    ('天堂电影院', 1988, '剧情', 9.2, 155, '意大利语', '朱塞佩·托纳多雷', '菲利普·努瓦雷', '那些吻戏，那些青春。', '1291828'),
    ('闻香识女人', 1992, '剧情', 9.1, 157, '英语', '马丁·布莱斯', '阿尔·帕西诺', '史上最美的探戈。', '1298624'),
    ('蝙蝠侠：黑暗骑士', 2008, '动作', 9.2, 152, '英语', '克里斯托弗·诺兰', '克里斯蒂安·贝尔,希斯·莱杰', '无尽的黑暗。', '1851857'),
    ('指环王3：王者无敌', 2003, '奇幻', 9.3, 201, '英语', '彼得·杰克逊', '伊利亚·伍德', '史诗的终章。', '1291552'),
    ('教父2', 1974, '犯罪', 9.3, 202, '英语', '弗朗西斯·福特·科波拉', '阿尔·帕西诺', '优雅的续集。', '1299131'),
    ('狮子王', 1994, '动画', 9.1, 89, '英语', '罗杰·阿勒斯', '马修·布罗德里克', '动物版哈姆雷特。', '1301753'),
    ('辩护人', 2013, '剧情', 9.2, 127, '韩语', '杨宇硕', '宋康昊', '电影即现实。', '21937445'),
    ('飞越疯人院', 1975, '剧情', 9.1, 133, '英语', '米洛斯·福尔曼', '杰克·尼科尔森', '不自由，毋宁死。', '1292224'),
    ('哈利·波特与魔法石', 2001, '奇幻', 9.2, 152, '英语', '克里斯·哥伦布', '丹尼尔·雷德克里夫', '魔法世界的入口。', '1295038'),
    ('活着', 1994, '剧情', 9.3, 132, '汉语', '张艺谋', '葛优,巩俐', '张艺谋最好的电影。', '1292365'),
    ('素媛', 2012, '剧情', 9.3, 122, '韩语', '李濬益', '薛景求', '受过伤害的人总是笑得最开心。', '4202302'),
    ('少年派的奇幻漂流', 2012, '冒险', 9.1, 127, '英语', '李安', '苏拉·沙玛', '瑰丽壮观的视觉史诗。', '1929469'),
    ('钢琴家', 2002, '战争', 9.3, 150, '英语', '罗曼·波兰斯基', '艾德里安·布洛迪', '战时的钢琴曲。', '1296736'),
    ('指环王1：护戒使者', 2001, '奇幻', 9.1, 178, '英语', '彼得·杰克逊', '伊利亚·伍德', '传说的开始。', '1291571'),
    ('鬼子来了', 2000, '喜剧', 9.3, 139, '汉语', '姜文', '姜文,香川照之', '对敌人的仁慈。', '1291858'),
    ('美国往事', 1984, '犯罪', 9.1, 229, '英语', '赛尔乔·莱翁内', '罗伯特·德尼罗', '往事如烟。', '1292262'),
    ('摔跤吧！爸爸', 2016, '剧情', 9.0, 161, '印地语', '涅提·蒂瓦里', '阿米尔·汗', '你不是在为你一个人战斗。', '26387939'),
    ('被嫌弃的松子的一生', 2006, '剧情', 9.0, 130, '日语', '中岛哲也', '中谷美纪', '以戏谑来戏谑戏谑。', '1787291'),
    ('小鞋子', 1997, '剧情', 9.2, 89, '波斯语', '马基德·马基迪', '默罕默德·阿米尔·纳吉', '奔跑的孩子。', '1303021'),
    ('忠犬八公物语', 1987, '剧情', 9.2, 96, '日语', '神山征二郎', '仲代达矢', '八公的故事。', '1959194'),
    ('大闹天宫', 1964, '动画', 9.4, 114, '汉语', '万籁鸣', '邱岳峰', '经典国产动画。', '1428581'),
    ('天空之城', 1986, '动画', 9.2, 125, '日语', '宫崎骏', '寺田农', '宫崎骏的开始。', '1291583'),
    ('萤火虫之墓', 1988, '动画', 9.0, 89, '日语', '高畑勋', '辰己努', '战争下的孩子。', '1293318'),
    ('黑客帝国', 1999, '科幻', 9.1, 136, '英语', '莉莉·沃卓斯基', '基努·里维斯', '革命之作。', '1291843'),
    ('指环王2：双塔奇兵', 2002, '奇幻', 9.2, 179, '英语', '彼得·杰克逊', '伊利亚·伍德', '中土大战。', '1291572'),
    ('闻香识女人', 1992, '剧情', 9.1, 157, '英语', '马丁·布莱斯', '阿尔·帕西诺', '探戈。', '1298624'),
    ('饮食男女', 1994, '剧情', 9.2, 124, '汉语', '李安', '郎雄', '人生百味。', '1291818'),
    ('驯龙高手', 2010, '动画', 9.1, 98, '英语', '迪恩·德布洛斯', '杰伊·巴鲁切尔', '圆满结局。', '2353023'),
    ('功夫', 2004, '喜剧', 9.0, 99, '粤语', '周星驰', '周星驰', '警恶惩奸。', '1291543'),
    ('窃听风暴', 2006, '剧情', 9.2, 137, '德语', '弗洛里安·亨克尔·冯·多纳斯马尔克', '乌尔里希·穆埃', '别样人生。', '1900841'),
    ('本杰明·巴顿奇事', 2008, '剧情', 9.0, 166, '英语', '大卫·芬奇', '布拉德·皮特', '在时间之河里感受溺水之苦。', '1485260'),
    ('喜宴', 1993, '剧情', 9.0, 108, '汉语', '李安', '归亚蕾', '中国家庭的喜怒哀乐。', '1303037'),
    ('阳光姐妹淘', 2011, '喜剧', 9.0, 124, '韩语', '姜炯哲', '沈恩京', '再多各自奔忙。', '4917726'),
    ('七宗罪', 1995, '犯罪', 9.0, 127, '英语', '大卫·芬奇', '摩根·弗里曼', '警察抓小偷。', '1292223'),
    ('剪刀手爱德华', 1990, '奇幻', 9.0, 105, '英语', '蒂姆·波顿', '约翰尼·德普', '浪漫忧郁的成人童话。', '1292370'),
    ('勇敢的心', 1995, '历史', 9.0, 178, '英语', '梅尔·吉布森', '梅尔·吉布森', 'Freedom!', '1294639'),
    ('断背山', 2005, '剧情', 9.0, 134, '英语', '李安', '希斯·莱杰', '每个人心中都有一座断背山。', '1418834'),
    ('菊次郎的夏天', 1999, '喜剧', 9.0, 121, '日语', '北野武', '北野武', '从没见过那么流氓的温柔。', '1293359'),
]


def poster_url(subject_id: str) -> str:
    return f'https://img2.doubanio.com/view/photo/s_ratio_poster/public/p{subject_id}.jpg'


def fetch_top250_page(start: int) -> list:
    url = 'https://movie.douban.com/top250'
    resp = requests.get(url, params={'start': start}, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, 'html.parser')
    items = []
    for li in soup.select('ol.grid_view li'):
        title_el = li.select_one('span.title')
        if not title_el:
            continue
        title = title_el.get_text(strip=True)
        link = li.select_one('div.pic a') or li.select_one('a')
        href = link.get('href', '') if link else ''
        sid_match = re.search(r'/subject/(\d+)/', href)
        subject_id = sid_match.group(1) if sid_match else ''

        rating_el = li.select_one('span.rating_num')
        rating = float(rating_el.get_text()) if rating_el else 8.0

        quote_el = li.select_one('span.inq')
        description = quote_el.get_text(strip=True) if quote_el else ''
        if not description:
            quote2 = li.select_one('p.quote span.inq')
            if quote2:
                description = quote2.get_text(strip=True)

        pic = li.select_one('div.pic img') or li.select_one('img')
        img_url = pic.get('src', '') if pic else poster_url(subject_id)

        year, genre, language = 2000, '剧情', '未知'
        for p in li.select('div.bd p'):
            text = p.get_text(' ', strip=True)
            if re.search(r'\d{4}', text) and '/' in text:
                ym = re.search(r'(\d{4})', text)
                if ym:
                    year = int(ym.group(1))
                parts = [x.strip() for x in text.split('/') if x.strip()]
                if len(parts) >= 2:
                    language = parts[1]
                if len(parts) >= 3:
                    genre = parts[2].split()[0]
                break

        items.append({
            'title': title,
            'year': year,
            'genre': genre,
            'rating': rating,
            'duration': 120,
            'language': language,
            'director': '—',
            'stars': '—',
            'description': description or f'《{title}》是一部高分经典影片。',
            'poster_url': img_url,
            'douban_id': subject_id,
        })
    return items


def fetch_detail(movie: dict) -> dict:
    sid = movie.get('douban_id')
    if not sid:
        return movie
    try:
        resp = requests.get(
            f'https://movie.douban.com/subject/{sid}/',
            headers=HEADERS,
            timeout=12,
        )
        if resp.status_code != 200:
            return movie
        soup = BeautifulSoup(resp.text, 'html.parser')

        directors = [a.get_text(strip=True) for a in soup.select('a[rel="v:directedBy"]')]
        if directors:
            movie['director'] = ' / '.join(directors)[:40]

        stars = [a.get_text(strip=True) for a in soup.select('a[rel="v:starring"]')[:4]]
        if stars:
            movie['stars'] = ','.join(stars)[:80]

        year_el = soup.select_one('span.year')
        if year_el:
            ym = re.search(r'(\d{4})', year_el.get_text())
            if ym:
                movie['year'] = int(ym.group(1))

        genres = [g.get_text(strip=True) for g in soup.select('span[property="v:genre"]')]
        if genres:
            movie['genre'] = genres[0]

        runtime = soup.select_one('span[property="v:runtime"]')
        if runtime:
            tm = re.search(r'(\d+)', runtime.get_text())
            if tm:
                movie['duration'] = int(tm.group(1))

        summary = soup.select_one('span[property="v:summary"]')
        if summary:
            movie['description'] = summary.get_text(strip=True)[:220]

        og = soup.select_one('meta[property="og:image"]')
        if og and og.get('content'):
            movie['poster_url'] = og['content']
    except Exception as e:
        print(f'  详情跳过 {movie["title"]}: {e}')
    return _enrich_from_fallback(movie)


def _enrich_from_fallback(movie: dict) -> dict:
    fb_map = {row[0]: row for row in FALLBACK_MOVIES}
    row = fb_map.get(movie['title'])
    if not row:
        return movie
    _, year, genre, _, duration, lang, director, stars, desc, _ = row
    country_like = {'美国', '中国大陆', '日本', '韩国', '英国', '法国', '德国', '意大利', '印度', '未知'}
    if movie.get('year', 2000) == 2000:
        movie['year'] = year
    if movie.get('genre') in country_like or movie.get('genre') == '剧情':
        movie['genre'] = genre
    if movie.get('language') in country_like | {'未知', ''}:
        movie['language'] = lang
    if movie.get('director') in ('—', '', None):
        movie['director'] = director
    if movie.get('stars') in ('—', '', None):
        movie['stars'] = stars
    if '高分经典' in movie.get('description', ''):
        movie['description'] = desc
    if movie.get('duration') == 120 and duration:
        movie['duration'] = duration
    return movie


def fallback_rows(limit: int) -> list:
    rows = []
    seen = set()
    for item in FALLBACK_MOVIES:
        if item[0] in seen:
            continue
        seen.add(item[0])
        title, year, genre, rating, duration, lang, director, stars, desc, sid = item
        rows.append({
            'title': title,
            'year': year,
            'genre': genre,
            'rating': rating,
            'duration': duration,
            'language': lang,
            'director': director,
            'stars': stars,
            'description': desc,
            'poster_url': f'https://img1.doubanio.com/view/photo/s_ratio_poster/public/p{sid}.jpg',
            'douban_id': sid,
        })
        if len(rows) >= limit:
            break
    return rows


def write_csv(movies: list):
    os.makedirs(DATA_DIR, exist_ok=True)
    fieldnames = [
        'id', 'title', 'year', 'genre', 'rating', 'duration', 'language',
        'director', 'stars', 'description', 'poster_url', 'douban_id',
    ]
    with open(OUTPUT, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for i, m in enumerate(movies, 1):
            row = {'id': i, **m}
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int, default=60, help='目标电影数量')
    parser.add_argument('--detail', action='store_true', help='抓取详情页补全导演等信息')
    args = parser.parse_args()

    all_movies = []
    print('正在抓取豆瓣 Top250…')
    for start in range(0, 250, 25):
        try:
            page = fetch_top250_page(start)
            print(f'  start={start} 获得 {len(page)} 部')
            all_movies.extend(page)
            if len(all_movies) >= args.limit:
                break
            time.sleep(random.uniform(1.5, 3))
        except Exception as e:
            print(f'  页面失败 start={start}: {e}')
            break

    if len(all_movies) < args.limit:
        print(f'在线抓取仅 {len(all_movies)} 部，合并内置片单…')
        existing = {m['title'] for m in all_movies}
        for m in fallback_rows(args.limit):
            if m['title'] not in existing:
                all_movies.append(m)
                existing.add(m['title'])

    all_movies = all_movies[: args.limit]

    if args.detail:
        print('补全详情页信息…')
        for i, m in enumerate(all_movies):
            all_movies[i] = fetch_detail(m)
            if (i + 1) % 10 == 0:
                print(f'  已处理 {i + 1}/{len(all_movies)}')
            time.sleep(random.uniform(0.8, 1.5))

    write_csv(all_movies)
    print(f'已写入 {len(all_movies)} 部电影 -> {OUTPUT}')


if __name__ == '__main__':
    main()
