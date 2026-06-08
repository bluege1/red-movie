"""海报生成：通义万相（每次 prompt 带随机创意要素）。"""
import base64
import os
import random

import requests

from services.ai_service import AIServiceError, _ensure_api_key

IMAGE_MODEL = 'wanx-v1'

CREATIVE_HINTS = [
    '强烈光影对比，电影级构图',
    '主角剪影居中，史诗感',
    '冷暖色调对撞，戏剧张力',
    '极简留白，高级质感',
    '雨夜霓虹，赛博氛围',
    '胶片颗粒质感，怀旧色调',
    '水墨意境与写实结合',
    '对称构图，视觉冲击力',
    '低角度仰拍，英雄式构图',
    '特写眼神，情绪饱满',
]


def generate_poster(movie_title: str, style: str) -> dict:
    _ensure_api_key()
    import dashscope
    from dashscope import ImageSynthesis

    dashscope.api_key = os.environ['DASHSCOPE_API_KEY']
    hint = random.choice(CREATIVE_HINTS)
    seed = random.randint(10000, 99999)
    prompt = (
        f'电影《{movie_title}》的官方宣传海报，{style}视觉风格，{hint}。'
        f'高质量，电影感，无文字水印。创意编号{seed}。'
    )
    try:
        rsp = ImageSynthesis.call(
            model=IMAGE_MODEL,
            prompt=prompt,
            n=1,
            size='1024*1024',
            style='<auto>',
        )
        if rsp.status_code == 200:
            img_url = rsp.output.results[0].url
            img_data = requests.get(img_url, timeout=30).content
            b64 = base64.b64encode(img_data).decode('utf-8')
            return {'image_base64': b64, 'source': 'qwen-wanx'}
        raise AIServiceError(getattr(rsp, 'message', '通义万相生成失败'))
    except AIServiceError:
        raise
    except Exception as e:
        raise AIServiceError(f'海报生成异常: {e}') from e
