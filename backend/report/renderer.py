"""报告渲染器 —— Markdown / JSON / HTML / PDF."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict

import markdown
from jinja2 import Template

from backend.config import get_biz_config
from backend.logger import logger

# PDF 仅在非 Windows 可用
try:
    from weasyprint import HTML as WeasyHTML
    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False


_DEFAULT_HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>{{ title }}</title>
    <style>
        body { font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; max-width: 800px; margin: 40px auto; padding: 20px; color: #333; line-height: 1.6; }
        h1 { color: #2563eb; border-bottom: 2px solid #e5e7eb; padding-bottom: 10px; }
        h2 { color: #374151; margin-top: 30px; border-left: 4px solid #2563eb; padding-left: 12px; }
        h3 { color: #4b5563; }
        blockquote { background: #f3f4f6; border-left: 4px solid #2563eb; padding: 12px 16px; margin: 0; border-radius: 4px; }
        code { background: #f3f4f6; padding: 2px 6px; border-radius: 4px; font-size: 0.9em; }
        pre { background: #1f2937; color: #e5e7eb; padding: 16px; border-radius: 8px; overflow-x: auto; }
        table { border-collapse: collapse; width: 100%; margin: 16px 0; }
        th, td { border: 1px solid #d1d5db; padding: 8px 12px; text-align: left; }
        th { background: #f9fafb; }
        .header { text-align: center; margin-bottom: 40px; }
        .header .logo { font-size: 24px; font-weight: bold; color: #2563eb; }
        .footer { margin-top: 40px; padding-top: 20px; border-top: 1px solid #e5e7eb; font-size: 0.85em; color: #6b7280; }
        .badge { display: inline-block; padding: 4px 10px; border-radius: 12px; font-size: 0.8em; font-weight: 600; }
        .badge-pass { background: #d1fae5; color: #065f46; }
        .badge-fail { background: #fee2e2; color: #991b1b; }
    </style>
</head>
<body>
    <div class="header">
        <div class="logo">🏥 MedAgentPro</div>
        <div style="color:#6b7280;margin-top:8px;">智能问诊报告</div>
    </div>
    {{ content | safe }}
    <div class="footer">
        本报告由 AI 辅助生成，仅供参考，不作为最终医疗诊断依据。
    </div>
</body>
</html>
"""


class ReportRenderer:
    """报告渲染器."""

    def __init__(self):
        self.template_path = Path(__file__).parent / "templates" / "report.html.j2"
        self.template = self._load_template()

    def _load_template(self) -> Template:
        if self.template_path.exists():
            return Template(self.template_path.read_text(encoding="utf-8"))
        return Template(_DEFAULT_HTML_TEMPLATE)

    def to_html(self, markdown_text: str, title: str = "MedAgentPro 智能问诊报告") -> str:
        """Markdown → HTML."""
        md = markdown.Markdown(extensions=["extra", "nl2br", "tables"])
        html_content = md.convert(markdown_text)
        return self.template.render(title=title, content=html_content)

    def to_pdf(self, markdown_text: str, title: str = "MedAgentPro 智能问诊报告", output_path: str | None = None) -> str | None:
        """Markdown → PDF，返回文件路径（非 Windows）."""
        if not WEASYPRINT_AVAILABLE:
            logger.warning("weasyprint 不可用（Windows 环境），跳过 PDF 生成")
            return None
        html = self.to_html(markdown_text, title)
        if output_path is None:
            output_path = f"/tmp/{title.replace(' ', '_')}.pdf"
        WeasyHTML(string=html).write_pdf(output_path)
        logger.info(f"PDF 已生成: {output_path}")
        return output_path

    def to_json(self, data: Dict[str, Any]) -> str:
        """Dict → JSON 字符串."""
        return json.dumps(data, ensure_ascii=False, indent=2, default=str)
