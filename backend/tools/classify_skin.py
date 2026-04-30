"""皮肤病图像分类工具 —— 【预留接口】"""

from __future__ import annotations

import asyncio
from typing import Optional

from langchain_core.tools import tool

from backend.logger import logger


@tool
def classify_skin(image_base64: str) -> dict:
    """调用皮肤病图像分类模型，输入患者皮肤图片的 base64 编码，输出分类结果.

    Args:
        image_base64: 图片的 base64 编码字符串（含或不含 data:image 前缀均可）

    Returns:
        {"condition": str, "confidence": float, "details": str}
    """
    # TODO: 接入真实皮肤病分类模型（如 ResNet/ViT 微调模型）
    logger.info("🖼️  classify_skin 被调用（当前为 MOCK）")
    return {
        "condition": "待接入真实模型",
        "confidence": 0.0,
        "details": "这是预留接口，当前返回模拟数据。请接入真实图像分类服务。",
    }
