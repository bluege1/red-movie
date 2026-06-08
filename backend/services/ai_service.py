"""通义千问：影评 / 推荐语生成（每次调用结果不同）。"""
import os
import random
from typing import Optional

from services.review_engine import load_douban_reviews, _match_movie_reviews

TEXT_MODEL = 'qwen-max'

STYLE_SYSTEM = {
    '专业影评人': (
        '你是一位资深电影评论家，文风客观、深刻，善于从叙事、镜头、表演与主题层面分析。'
        '每次写作角度要有所不同，避免重复套路。'
    ),
    '幽默吐槽': (
        '你是一位风趣犀利的吐槽博主，语言幽默、有梗，可适度夸张，但不要人身攻击。'
        '每次吐槽的切入点尽量新颖。'
    ),
    '小红书安利': (
        '你是一位小红书电影博主，语气热情、有感染力，可适度使用 emoji 与网络用语。'
        '每次安利侧重不同亮点。'
    ),
}

TAGLINE_SYSTEM = {
    '专业影评人': '你擅长写凝练、有文学感的电影推荐语，一句话点出影片价值。',
    '幽默吐槽': '你擅长写让人会心一笑的短推荐语，带点调侃但不刻薄。',
    '小红书安利': '你擅长写适合小红书发布的短推荐语，有感染力、可带 emoji。',
}


class AIServiceError(Exception):
    pass


def _ensure_api_key():
    key = os.environ.get('DASHSCOPE_API_KEY', '').strip()
    if not key:
        raise AIServiceError('未配置 DASHSCOPE_API_KEY，请在环境变量中设置阿里云 DashScope 密钥')
    return key


def _douban_context(movie_title: str, limit: int = 3) -> str:
    """将豆瓣短评作为参考语境（仅供 AI 把握语感，不直接输出）。"""
    corpus = load_douban_reviews()
    matched = _match_movie_reviews(movie_title, corpus)[:limit]
    if not matched:
        return ''
    lines = [f'- {r["content"][:80]}' for r in matched]
    return '以下豆瓣观众评论仅供把握语感，请勿照抄：\n' + '\n'.join(lines)


def _call_qwen(system: str, user: str, temperature: float = 0.92) -> str:
    _ensure_api_key()
    import dashscope
    from dashscope import Generation

    dashscope.api_key = os.environ['DASHSCOPE_API_KEY']
    response = Generation.call(
        model=TEXT_MODEL,
        messages=[
            {'role': 'system', 'content': system},
            {'role': 'user', 'content': user},
        ],
        result_format='message',
        temperature=temperature,
        top_p=0.95,
    )
    if response.status_code == 200:
        return response.output.choices[0].message.content.strip()
    raise AIServiceError(getattr(response, 'message', '通义千问调用失败'))


def _movie_context(meta: Optional[dict]) -> str:
    if not meta:
        return ''
    parts = []
    for key, label in (
        ('year', '年份'),
        ('genre', '类型'),
        ('director', '导演'),
        ('stars', '主演'),
        ('rating', '豆瓣评分'),
        ('description', '简介'),
    ):
        val = meta.get(key)
        if val:
            parts.append(f'{label}：{val}')
    return '\n'.join(parts)


def generate_review(movie_title: str, style: str, movie_meta: Optional[dict] = None) -> dict:
    style = style if style in STYLE_SYSTEM else '专业影评人'
    seed = random.randint(1000, 999999)
    douban_hint = _douban_context(movie_title)
    meta_hint = _movie_context(movie_meta)

    user = (
        f'请为电影《{movie_title}》写一篇 180～260 字的影评，风格：{style}。\n'
        f'创作编号 #{seed}，必须与以往任何版本都不同。\n'
    )
    if meta_hint:
        user += f'\n电影信息：\n{meta_hint}\n'
    if douban_hint:
        user += f'\n{douban_hint}\n'

    text = _call_qwen(STYLE_SYSTEM[style], user, temperature=random.uniform(0.88, 0.98))
    return {'review': text, 'style': style, 'source': 'qwen'}


def generate_tagline(movie_title: str, style: str, movie_meta: Optional[dict] = None) -> dict:
    style = style if style in TAGLINE_SYSTEM else '小红书安利'
    seed = random.randint(1000, 999999)
    meta_hint = _movie_context(movie_meta)

    user = (
        f'请为电影《{movie_title}》写一条 25～45 字的推荐语（一句话），风格：{style}。\n'
        f'创作编号 #{seed}，每次要有新意，只输出推荐语正文。\n'
    )
    if meta_hint:
        user += f'\n电影信息：\n{meta_hint}'

    text = _call_qwen(TAGLINE_SYSTEM[style], user, temperature=random.uniform(0.9, 1.0))
    return {'tagline': text, 'style': style, 'source': 'qwen'}
