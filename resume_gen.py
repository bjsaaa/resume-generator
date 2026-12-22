# -*- coding: utf-8 -*-
"""简历生成核心：多模板 + JD 关键词匹配 + PDF 渲染（reportlab）"""

import base64
import io
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    FrameBreak,
    Image as RLImage,
    NextPageTemplate,
    PageTemplate,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.flowables import HRFlowable

_FONTS = None


def _try_register(name, path, index=0):
    try:
        pdfmetrics.registerFont(TTFont(name, path, subfontIndex=index))
        return True
    except Exception:
        return False


def register_fonts():
    global _FONTS
    if _FONTS:
        return _FONTS

    candidates = [
        ("MSYaHei", "C:/Windows/Fonts/msyh.ttc", 0,
         "MSYaHei-Bold", "C:/Windows/Fonts/msyhbd.ttc", 0),
        ("SimHei", "C:/Windows/Fonts/simhei.ttf", 0,
         "SimHei", "C:/Windows/Fonts/simhei.ttf", 0),
        ("PingFang", "/System/Library/Fonts/PingFang.ttc", 0,
         "PingFang-Bold", "/System/Library/Fonts/PingFang.ttc", 0),
        ("NotoSansCJK", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0,
         "NotoSansCJK-Bold", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 0),
        ("WQY", "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 0,
         "WQY", "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 0),
    ]

    for reg_name, reg_path, reg_idx, bold_name, bold_path, bold_idx in candidates:
        if not Path(reg_path).exists():
            continue
        if not _try_register(reg_name, reg_path, reg_idx):
            continue
        if Path(bold_path).exists():
            _try_register(bold_name, bold_path, bold_idx)
        else:
            _try_register(bold_name, reg_path, reg_idx)
        try:
            registerFontFamily(
                reg_name,
                normal=reg_name, bold=bold_name,
                italic=reg_name, boldItalic=bold_name,
            )
        except Exception:
            pass
        _FONTS = (reg_name, bold_name)
        return _FONTS

    _FONTS = ("Helvetica", "Helvetica-Bold")
    return _FONTS


TEMPLATES = {
    "classic": {
        "id": "classic",
        "name": "经典蓝 · 单栏",
        "desc": "标准商务风，个人信息与简介合并排版，适合大多数岗位",
        "layout": "single",
        "accent": "#1F4E79",
        "text": "#333333",
        "sub": "#666666",
        "margin_cm": 2.0,
        "font_size": 10.0,
        "heading_size": 13.0,
        "name_size": 22.0,
        "line_spacing": 15.0,
    },
    "sidebar": {
        "id": "sidebar",
        "name": "现代双栏 · 侧边栏",
        "desc": "左侧照片/联系/教育/技能，右侧简介/经历/项目",
        "layout": "sidebar",
        "accent": "#0F766E",
        "text": "#2D3748",
        "sub": "#64748B",
        "sidebar_bg": "#EEF5F4",
        "margin_cm": 1.5,
        "font_size": 9.5,
        "heading_size": 12.5,
        "name_size": 18.0,
        "line_spacing": 14.5,
    },
    "minimal": {
        "id": "minimal",
        "name": "极简黑白 · 紧凑",
        "desc": "无多余色块，清爽紧凑，适合技术/校招/ATS",
        "layout": "single",
        "accent": "#1A1A1A",
        "text": "#222222",
        "sub": "#666666",
        "margin_cm": 1.6,
        "font_size": 9.5,
        "heading_size": 12.0,
        "name_size": 19.0,
        "line_spacing": 14.0,
    },
}


def get_templates():
    return [
        {"id": t["id"], "name": t["name"], "desc": t["desc"]}
        for t in TEMPLATES.values()
    ]


SKILL_DICT = [
    "Python", "Java", "Go", "Golang", "C++", "C#", "JavaScript", "TypeScript",
    "Ruby", "PHP", "Rust", "Swift", "Kotlin", "Scala", "Shell", "SQL", "Perl",
    "Django", "Flask", "FastAPI", "Tornado", "Spring", "Spring Boot",
    "Spring Cloud", "MyBatis", "Hibernate", "React", "Vue", "Angular",
    "Node.js", "Express", "Koa", "Next.js", "Nuxt", "jQuery", "Bootstrap",
    "Element UI", "Ant Design", "ECharts", "D3.js",
    "AI", "大模型", "LLM", "AIGC", "Agent", "RAG", "Prompt",
    "向量数据库", "Milvus", "Faiss", "Chroma", "Pinecone", "Qdrant",
    "Embedding", "微调", "Fine-tuning", "LangChain", "LlamaIndex",
    "Transformer", "模型训练", "模型部署", "推理优化",
    "PyTorch", "TensorFlow", "Keras", "Scikit-learn", "Pandas", "NumPy",
    "机器学习", "深度学习", "自然语言处理", "NLP", "计算机视觉", "CV",
    "数据采集", "数据清洗", "数据转换", "数据治理", "数据集", "数据质量",
    "数据模型", "数据建模", "数据报表", "报表", "看板", "BI",
    "Tableau", "PowerBI", "Superset", "Metabase", "数据可视化",
    "ETL", "DataX", "Kettle", "Airflow", "DolphinScheduler",
    "大数据", "实时计算", "离线计算", "数据仓库", "数仓",
    "Spark", "Hadoop", "Flink", "Hive", "OLAP", "Doris", "StarRocks",
    "ClickHouse", "推荐系统", "数据挖掘",
    "MySQL", "PostgreSQL", "Oracle", "SQL Server", "MongoDB", "Redis",
    "Elasticsearch", "HBase", "TiDB", "Neo4j",
    "Docker", "Kubernetes", "K8s", "Nginx", "Kafka", "RabbitMQ",
    "RocketMQ", "Zookeeper", "Jenkins", "GitLab", "GitHub", "Git",
    "Maven", "Gradle", "Webpack", "Vite", "Linux", "Unix",
    "Prometheus", "Grafana", "ELK", "Celery", "Scrapy",
    "AWS", "Azure", "GCP", "阿里云", "腾讯云", "华为云",
    "微服务", "分布式", "高并发", "高可用", "负载均衡", "消息队列",
    "缓存", "数据库优化", "性能优化", "架构设计", "系统设计", "领域驱动",
    "技术选型", "运维管理", "DevOps", "CI/CD", "敏捷开发", "Scrum",
    "TDD", "单元测试", "质量管控",
    "前端", "后端", "全栈", "移动端", "Android", "iOS", "小程序",
    "电商", "交易平台", "支付", "风控", "金融", "游戏", "教育", "医疗",
    "SaaS", "ERP", "CRM", "物联网", "区块链",
    "团队管理", "项目管理", "沟通能力", "责任心", "学习能力", "抗压能力",
]


def extract_keywords(jd_text: str):
    if not jd_text:
        return set()
    found = set()
    for skill in SKILL_DICT:
        if re.match(r"^[\x00-\x7F]+$", skill):
            if re.search(r"(?<![A-Za-z0-9])" + re.escape(skill) + r"(?![A-Za-z0-9])",
                         jd_text, re.IGNORECASE):
                found.add(skill)
        else:
            if skill in jd_text:
                found.add(skill)
    return found


def score_text(text: str, keywords):
    if not text or not keywords:
        return 0
    low = text.lower()
    return sum(1 for kw in keywords if kw.lower() in low)


def escape_xml(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def highlight_keywords(escaped_text, keywords):
    if not escaped_text or not keywords:
        return escaped_text
    spans = []
    low = escaped_text.lower()
    for kw in keywords:
        kw_low = kw.lower()
        start = 0
        while True:
            idx = low.find(kw_low, start)
            if idx == -1:
                break
            spans.append((idx, idx + len(kw_low)))
            start = idx + len(kw_low)
    if not spans:
        return escaped_text

    spans.sort()
    merged = []
    for s, e in spans:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))

    parts, last = [], 0
    for s, e in merged:
        parts.append(escaped_text[last:s])
        parts.append(f"<b>{escaped_text[s:e]}</b>")
        last = e
    parts.append(escaped_text[last:])
    return "".join(parts)


def format_text(text, keywords):
    if text is None or text == "":
        return ""
    return highlight_keywords(escape_xml(text), keywords)


class ResumeBuilder:
    def __init__(self, profile, jd_text="", template="classic"):
        self.profile = profile or {}
        self.keywords = extract_keywords(jd_text or "")
        self.regular_font, self.bold_font = register_fonts()

        self.template_id = template if template in TEMPLATES else "classic"
        self.tpl = TEMPLATES[self.template_id]

        self.accent_hex = self.tpl["accent"]
        self.accent = colors.HexColor(self.tpl["accent"])
        self.text_color = colors.HexColor(self.tpl["text"])
        self.sub_color = colors.HexColor(self.tpl["sub"])
        self.margin_cm = self.tpl["margin_cm"]
        self.usable_width = A4[0] - 2 * self.margin_cm * cm

        fs = self.tpl["font_size"]
        ls = self.tpl["line_spacing"]
        hs = self.tpl["heading_size"]
        ns = self.tpl["name_size"]

        align = TA_LEFT if self.template_id == "minimal" else TA_CENTER
        name_align = TA_LEFT if self.template_id == "minimal" else TA_CENTER

        self.s_name = ParagraphStyle(
            "name", fontName=self.bold_font, fontSize=ns, leading=ns * 1.28,
            textColor=self.accent, alignment=name_align, spaceAfter=3)
        self.s_title = ParagraphStyle(
            "title", fontName=self.regular_font, fontSize=fs + 1.2, leading=ls + 1,
            textColor=self.accent, alignment=align, spaceAfter=6)
        self.s_section = ParagraphStyle(
            "section", fontName=self.bold_font, fontSize=hs, leading=hs + 5,
            textColor=self.accent, spaceBefore=8 if self.template_id != "minimal" else 6,
            spaceAfter=2)
        self.s_body = ParagraphStyle(
            "body", fontName=self.regular_font, fontSize=fs, leading=ls,
            textColor=self.text_color, spaceAfter=3)
        self.s_contact_item = ParagraphStyle(
            "contact_item", fontName=self.regular_font, fontSize=max(fs - 0.5, 8.8),
            leading=ls - 1, textColor=self.sub_color, spaceAfter=1)
        self.s_bullet = ParagraphStyle(
            "bullet", fontName=self.regular_font, fontSize=fs, leading=ls,
            textColor=self.text_color, leftIndent=13, firstLineIndent=-9,
            spaceAfter=1.5)
        self.s_item_left = ParagraphStyle(
            "item_left", fontName=self.regular_font, fontSize=fs + 0.5, leading=ls,
            textColor=self.text_color)
        self.s_item_right = ParagraphStyle(
            "item_right", fontName=self.regular_font, fontSize=fs - 0.3, leading=ls,
            textColor=self.sub_color, alignment=TA_RIGHT)
        self.s_sub = ParagraphStyle(
            "sub", fontName=self.regular_font, fontSize=max(fs - 1, 8.5), leading=ls - 1.5,
            textColor=self.sub_color, spaceAfter=2)

        # 侧边栏专用样式
        self.sb_name = ParagraphStyle(
            "sb_name", fontName=self.bold_font, fontSize=ns, leading=ns * 1.25,
            textColor=self.accent, alignment=TA_CENTER, spaceAfter=2)
        self.sb_title = ParagraphStyle(
            "sb_title", fontName=self.regular_font, fontSize=fs + 0.3, leading=ls,
            textColor=self.sub_color, alignment=TA_CENTER, spaceAfter=6)
        self.sb_section = ParagraphStyle(
            "sb_section", fontName=self.bold_font, fontSize=fs + 1.5, leading=ls + 2,
            textColor=self.accent, spaceBefore=8, spaceAfter=3)
        self.sb_body = ParagraphStyle(
            "sb_body", fontName=self.regular_font, fontSize=max(fs - 0.5, 8.5), leading=ls - 1,
            textColor=self.text_color, spaceAfter=2.5)
        self.sb_bullet = ParagraphStyle(
            "sb_bullet", fontName=self.regular_font, fontSize=max(fs - 0.8, 8.2), leading=ls - 1.5,
            textColor=self.text_color, leftIndent=10, firstLineIndent=-7, spaceAfter=1.5)
        self.sb_contact = ParagraphStyle(
            "sb_contact", fontName=self.regular_font, fontSize=max(fs - 0.8, 8.2), leading=ls - 1.5,
            textColor=self.text_color, spaceAfter=2)

    # ---------- 通用工具 ----------
    def _hr(self, thickness=None, color=None):
        if thickness is None:
            thickness = 0.6 if self.template_id == "minimal" else 1.0
        return HRFlowable(
            width="100%", thickness=thickness,
            color=color or self.accent, spaceBefore=0, spaceAfter=4
        )

    def _section_header(self, title, sb=False):
        style = self.sb_section if sb else self.s_section
        return [Paragraph(title, style), self._hr(thickness=0.6 if sb else None)]

    @staticmethod
    def _clean_optional(val):
        if val is None:
            return ""
        s = str(val).strip()
        if s.lower() in ("", "无", "暂无", "none", "null", "-", "—", "/", "n/a"):
            return ""
        return s

    def _normalize_github(self, val):
        gh = self._clean_optional(val)
        if not gh:
            return ""
        if gh.startswith("http://") or gh.startswith("https://"):
            return gh
        cleaned = gh.lstrip("/")
        if cleaned.lower().startswith("www."):
            cleaned = cleaned[4:]
        if not cleaned.lower().startswith("github.com/"):
            cleaned = "github.com/" + cleaned
        return cleaned

    def _collect_contacts(self):
        """返回 [(label, value)]，自动去空、去重，并根据开关决定是否显示"""
        basic = self.profile.get("basic", {})
        items = []

        phone = self._clean_optional(basic.get("phone"))
        if phone:
            items.append(("电话", phone))

        email = self._clean_optional(basic.get("email"))
        if email:
            items.append(("邮箱", email))

        if basic.get("show_location", True) is not False:
            loc = self._clean_optional(basic.get("location") or basic.get("address"))
            if loc:
                items.append(("地址", loc))

        if basic.get("show_github", True) is not False:
            gh = self._normalize_github(basic.get("github"))
            if gh:
                items.append(("GitHub", gh))

        for key, label in [("website", "网站"), ("wechat", "微信")]:
            val = self._clean_optional(basic.get(key))
            if val:
                items.append((label, val))

        return items

    def _build_photo(self, photo_b64, max_w=2.8 * cm, max_h=3.8 * cm):
        if not photo_b64:
            return None
        b64 = photo_b64.split(",", 1)[1] if "," in photo_b64 else photo_b64
        try:
            raw = base64.b64decode(b64)
            reader = ImageReader(io.BytesIO(raw))
            iw, ih = reader.getSize()
            if iw <= 0 or ih <= 0:
                return None
            scale = min(max_w / iw, max_h / ih)
            w, h = iw * scale, ih * scale
            return RLImage(io.BytesIO(raw), width=w, height=h)
        except Exception:
            return None

    def _render_item(self, title, subtitle, period, location, highlights, sb=False):
        flows = []
        left_style = self.s_item_left
        right_style = self.s_item_right
        bullet_style = self.sb_bullet if sb else self.s_bullet

        left = f"<b>{format_text(title, self.keywords)}</b>" if title else ""
        if subtitle:
            left += ("&nbsp;&nbsp;|&nbsp;&nbsp;" if left else "") + format_text(subtitle, self.keywords)

        table = Table(
            [[Paragraph(left, left_style),
              Paragraph(format_text(period, self.keywords), right_style)]],
            colWidths=[self.usable_width * 0.74, self.usable_width * 0.26],
        )
        table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        flows.append(table)

        if location:
            flows.append(Paragraph(format_text(location, self.keywords), self.s_sub))
        for h in highlights:
            flows.append(Paragraph("• " + format_text(h, self.keywords), bullet_style))
        flows.append(Spacer(1, 3))
        return flows

    # ---------- 顶部姓名 + 合并的「个人介绍」 ----------
    def _build_top_name(self):
        basic = self.profile.get("basic", {})
        story = []
        if basic.get("name"):
            story.append(Paragraph(escape_xml(basic["name"]), self.s_name))
        if basic.get("title"):
            story.append(Paragraph(format_text(basic["title"], self.keywords), self.s_title))
        if self.template_id == "minimal":
            story.append(self._hr(thickness=0.6, color=colors.HexColor("#BBBBBB")))
        return story

    def _build_contact_and_summary(self):
        """把电话、邮箱、地址、GitHub、照片、个人简介合并到「个人介绍」模块内"""
        basic = self.profile.get("basic", {})
        summary = self._clean_optional(basic.get("summary"))
        contacts = self._collect_contacts()
        photo_max_w = 2.4 * cm if self.template_id == "minimal" else 2.8 * cm
        photo_max_h = 3.3 * cm if self.template_id == "minimal" else 3.8 * cm
        photo_flow = self._build_photo(basic.get("photo"), photo_max_w, photo_max_h)

        if not contacts and not summary and photo_flow is None:
            return []

        story = self._section_header("个人介绍")

        # 左侧/主列：联系方式 + 个人简介
        info_flows = []
        if contacts:
            # 两列网格展示联系方式，避免一行挤太长换行难看
            rows = []
            for i in range(0, len(contacts), 2):
                pair = contacts[i:i + 2]
                left_txt = f"<b>{pair[0][0]}：</b>{format_text(pair[0][1], self.keywords)}"
                right_txt = ""
                if len(pair) > 1:
                    right_txt = f"<b>{pair[1][0]}：</b>{format_text(pair[1][1], self.keywords)}"
                rows.append([
                    Paragraph(left_txt, self.s_contact_item),
                    Paragraph(right_txt, self.s_contact_item),
                ])
            contact_table = Table(rows, colWidths=[0.52 * self.usable_width, 0.48 * self.usable_width])
            contact_table.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ]))
            info_flows.append(contact_table)

        if summary:
            if info_flows:
                info_flows.append(Spacer(1, 4))
            info_flows.append(Paragraph(format_text(summary, self.keywords), self.s_body))

        # 有照片：左侧信息 + 右侧照片；无照片：直接铺满
        if photo_flow is not None:
            photo_col_w = 3.2 * cm
            info_col_w = self.usable_width - photo_col_w
            # 如果联系方式表格宽度是按 full usable_width 算的，这里需要按 info_col_w 重算
            if contacts:
                # 重建一次适配 info_col_w 的联系方式表
                rows = []
                for i in range(0, len(contacts), 2):
                    pair = contacts[i:i + 2]
                    left_txt = f"<b>{pair[0][0]}：</b>{format_text(pair[0][1], self.keywords)}"
                    right_txt = ""
                    if len(pair) > 1:
                        right_txt = f"<b>{pair[1][0]}：</b>{format_text(pair[1][1], self.keywords)}"
                    rows.append([
                        Paragraph(left_txt, self.s_contact_item),
                        Paragraph(right_txt, self.s_contact_item),
                    ])
                contact_table = Table(
                    rows, colWidths=[0.55 * info_col_w, 0.45 * info_col_w]
                )
                contact_table.setStyle(TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                ]))
                info_flows = [contact_table]
                if summary:
                    info_flows.append(Spacer(1, 4))
                    info_flows.append(Paragraph(format_text(summary, self.keywords), self.s_body))

            layout_table = Table(
                [[info_flows, photo_flow]],
                colWidths=[info_col_w, photo_col_w],
            )
            layout_table.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]))
            story.append(layout_table)
        else:
            story.extend(info_flows)

        return story

    # ---------- 其余内容模块 ----------
    def _build_education(self):
        edus = self.profile.get("education", [])
        if not edus:
            return []
        story = self._section_header("教育背景")
        for edu in edus:
            story.extend(self._render_item(
                edu.get("school", ""), edu.get("degree", ""),
                edu.get("period", ""), edu.get("location", ""),
                edu.get("highlights", []),
            ))
        return story

    def _build_experience(self):
        exps = self.profile.get("experiences", [])
        if not exps:
            return []

        def exp_score(exp):
            text = " ".join([exp.get("company", ""), exp.get("role", ""),
                             " ".join(exp.get("highlights", []))])
            return score_text(text, self.keywords)

        scored = sorted(exps, key=lambda e: -exp_score(e))
        story = self._section_header("工作经历")
        for exp in scored:
            story.extend(self._render_item(
                exp.get("company", ""), exp.get("role", ""),
                exp.get("period", ""), exp.get("location", ""),
                exp.get("highlights", []),
            ))
        return story

    def _build_projects(self):
        projs = self.profile.get("projects", [])
        if not projs:
            return []

        def proj_score(proj):
            tech = proj.get("tech", [])
            if isinstance(tech, list):
                tech = " ".join(tech)
            text = " ".join([proj.get("name", ""), proj.get("role", ""),
                             tech, " ".join(proj.get("highlights", []))])
            return score_text(text, self.keywords)

        scored = sorted(projs, key=lambda p: -proj_score(p))
        story = self._section_header("项目经历")
        for proj in scored:
            tech = proj.get("tech", [])
            if isinstance(tech, list):
                tech = " · ".join(tech)
            highlights = list(proj.get("highlights", []))
            if tech:
                highlights = [f"技术栈：{tech}"] + highlights
            story.extend(self._render_item(
                proj.get("name", ""), proj.get("role", ""),
                proj.get("period", ""), proj.get("location", ""),
                highlights,
            ))
        return story

    def _group_skills(self):
        skills = self.profile.get("skills", [])
        categories = {}
        for s in skills:
            if isinstance(s, dict):
                cat = s.get("category", "其他")
                categories.setdefault(cat, []).append(s)
            else:
                categories.setdefault("其他", []).append({"name": str(s)})
        return categories

    def _build_skills(self):
        categories = self._group_skills()
        if not categories:
            return []
        story = self._section_header("专业技能")

        def cat_score(cat, items):
            text = cat + " " + " ".join(i.get("name", "") for i in items)
            return score_text(text, self.keywords)

        for cat, items in sorted(categories.items(), key=lambda x: -cat_score(x[0], x[1])):
            items_sorted = sorted(items, key=lambda i: -score_text(i.get("name", ""), self.keywords))
            names = "、".join(format_text(i.get("name", ""), self.keywords) for i in items_sorted)
            line = f"<b>{escape_xml(cat)}：</b>{names}"
            story.append(Paragraph(line, self.s_body))
        return story

    def _build_other(self):
        other = self.profile.get("other", [])
        if not other:
            return []
        story = self._section_header("其他")
        for item in other:
            story.append(Paragraph("• " + format_text(item, self.keywords), self.s_bullet))
        return story

    # ---------- 构建：单栏模板 ----------
    def _build_single_column(self, output):
        doc = SimpleDocTemplate(
            output, pagesize=A4,
            leftMargin=self.margin_cm * cm, rightMargin=self.margin_cm * cm,
            topMargin=1.8 * cm, bottomMargin=1.8 * cm,
            title="简历", author=self.profile.get("basic", {}).get("name", ""),
        )
        story = []
        story.extend(self._build_top_name())
        story.extend(self._build_contact_and_summary())
        story.extend(self._build_education())
        story.extend(self._build_experience())
        story.extend(self._build_projects())
        story.extend(self._build_skills())
        story.extend(self._build_other())
        doc.build(story)

    # ---------- 构建：双栏侧边栏模板 ----------
    def _build_sidebar_flows(self, sidebar_w):
        self.usable_width = sidebar_w
        basic = self.profile.get("basic", {})
        flows = []

        photo = self._build_photo(basic.get("photo"), 3.0 * cm, 3.8 * cm)
        if photo is not None:
            img_table = Table([[photo]], colWidths=[sidebar_w])
            img_table.setStyle(TableStyle([
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]))
            flows.append(img_table)

        if basic.get("name"):
            flows.append(Paragraph(escape_xml(basic["name"]), self.sb_name))
        if basic.get("title"):
            flows.append(Paragraph(format_text(basic["title"], self.keywords), self.sb_title))

        contacts_items = self._collect_contacts()
        if contacts_items:
            flows.append(Paragraph("联系方式", self.sb_section))
            flows.append(self._hr(thickness=0.6))
            lines = [f"<b>{label}：</b>{escape_xml(val)}" for label, val in contacts_items]
            flows.append(Paragraph("<br/>".join(lines), self.sb_contact))

        edus = self.profile.get("education", [])
        if edus:
            flows.append(Paragraph("教育背景", self.sb_section))
            flows.append(self._hr(thickness=0.6))
            for edu in edus:
                flows.append(Paragraph(
                    f"<b>{format_text(edu.get('school', ''), self.keywords)}</b>",
                    self.sb_body))
                if edu.get("degree"):
                    flows.append(Paragraph(format_text(edu["degree"], self.keywords), self.sb_body))
                if edu.get("period") or edu.get("location"):
                    meta = " · ".join([x for x in [edu.get("period"), edu.get("location")] if x])
                    flows.append(Paragraph(format_text(meta, self.keywords), self.sb_contact))
                for h in edu.get("highlights", []):
                    flows.append(Paragraph("• " + format_text(h, self.keywords), self.sb_bullet))
                flows.append(Spacer(1, 3))

        categories = self._group_skills()
        if categories:
            flows.append(Paragraph("专业技能", self.sb_section))
            flows.append(self._hr(thickness=0.6))

            def cat_score(cat, items):
                text = cat + " " + " ".join(i.get("name", "") for i in items)
                return score_text(text, self.keywords)

            for cat, items in sorted(categories.items(), key=lambda x: -cat_score(x[0], x[1])):
                items_sorted = sorted(items, key=lambda i: -score_text(i.get("name", ""), self.keywords))
                names = "、".join(format_text(i.get("name", ""), self.keywords) for i in items_sorted)
                flows.append(Paragraph(f"<b>{escape_xml(cat)}</b>", self.sb_body))
                flows.append(Paragraph(names, self.sb_contact))

        return flows

    def _build_main_flows(self, main_w):
        self.usable_width = main_w
        flows = []

        summary = self._clean_optional(self.profile.get("basic", {}).get("summary"))
        if summary:
            flows.extend(self._section_header("个人简介"))
            flows.append(Paragraph(format_text(summary, self.keywords), self.s_body))

        flows.extend(self._build_experience())
        flows.extend(self._build_projects())
        flows.extend(self._build_other())
        return flows

    def _build_sidebar_doc(self, output):
        margin_x = 1.2 * cm
        margin_y = 1.4 * cm
        sidebar_w = 5.1 * cm
        gap = 0.7 * cm
        right_x = margin_x + sidebar_w + gap
        right_w = A4[0] - right_x - margin_x
        frame_h = A4[1] - 2 * margin_y
        sidebar_right_edge = margin_x + sidebar_w + gap * 0.55
        bg_hex = self.tpl.get("sidebar_bg", "#EEF5F4")

        def draw_bg(canvas, doc):
            canvas.saveState()
            canvas.setFillColor(colors.HexColor(bg_hex))
            canvas.rect(0, 0, sidebar_right_edge, A4[1], fill=1, stroke=0)
            canvas.setFillColor(self.accent)
            canvas.rect(sidebar_right_edge - 2, 0, 2, A4[1], fill=1, stroke=0)
            canvas.restoreState()

        doc = BaseDocTemplate(
            output, pagesize=A4,
            leftMargin=0, rightMargin=0, topMargin=0, bottomMargin=0,
            title="简历", author=self.profile.get("basic", {}).get("name", ""),
        )
        sidebar_frame = Frame(
            margin_x, margin_y, sidebar_w, frame_h,
            leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="sidebar"
        )
        main_frame = Frame(
            right_x, margin_y, right_w, frame_h,
            leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="main"
        )
        later_frame = Frame(
            right_x, margin_y, right_w, frame_h,
            leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="later_main"
        )
        doc.addPageTemplates([
            PageTemplate(id="first", frames=[sidebar_frame, main_frame], onPage=draw_bg),
            PageTemplate(id="later", frames=[later_frame], onPage=draw_bg),
        ])

        sidebar_flows = self._build_sidebar_flows(sidebar_w)
        main_flows = self._build_main_flows(right_w)
        story = sidebar_flows + [FrameBreak(), NextPageTemplate("later")] + main_flows
        doc.build(story)

    # ---------- 入口 ----------
    def build(self, output):
        if self.tpl["layout"] == "sidebar":
            self._build_sidebar_doc(output)
        else:
            self._build_single_column(output)