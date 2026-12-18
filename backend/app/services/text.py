"""Deterministic resume / JD / interview reasoning engine.

Every function here is pure and dependency-free so the product works without any
LLM credentials. When an OpenAI-compatible key is configured the agents use the
LLM to *rewrite prose*, but scoring, skill extraction and matching still come
from this module, which keeps results explainable and reproducible.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

# ---------------------------------------------------------------------------
# Skill library
# ---------------------------------------------------------------------------

# (name, category, aliases)
SKILL_LIBRARY: list[tuple[str, str, list[str]]] = [
    # 后端
    ("Python", "后端", ["python", "python3"]),
    ("Java", "后端", ["java"]),
    ("Go", "后端", ["golang", "go 语言", "go语言", "go开发"]),
    ("C++", "后端", ["c++"]),
    ("FastAPI", "后端", ["fastapi"]),
    ("Django", "后端", ["django"]),
    ("Flask", "后端", ["flask"]),
    ("Spring Boot", "后端", ["spring boot", "springboot", "spring"]),
    ("Node.js", "后端", ["node.js", "nodejs", "node"]),
    ("gRPC", "后端", ["grpc"]),
    ("RESTful API", "后端", ["restful", "rest api", "restful api"]),
    ("微服务", "后端", ["微服务", "microservice"]),
    ("分布式", "后端", ["分布式", "distributed"]),
    ("高并发", "后端", ["高并发", "高可用"]),
    ("消息队列", "后端", ["消息队列", "rocketmq", "kafka", "rabbitmq"]),
    ("设计模式", "后端", ["设计模式"]),
    # 前端
    ("JavaScript", "前端", ["javascript", "es6"]),
    ("TypeScript", "前端", ["typescript"]),
    ("React", "前端", ["react"]),
    ("Vue", "前端", ["vue"]),
    ("Next.js", "前端", ["next.js", "nextjs"]),
    ("HTML", "前端", ["html"]),
    ("CSS", "前端", ["css"]),
    ("Tailwind CSS", "前端", ["tailwind"]),
    ("Vite", "前端", ["vite"]),
    ("小程序", "前端", ["小程序"]),
    # AI / Agent
    ("大模型", "AI / Agent", ["大模型", "llm", "大语言模型"]),
    ("Agent", "AI / Agent", ["ai agent", "agent", "智能体"]),
    ("RAG", "AI / Agent", ["rag", "检索增强"]),
    ("LangChain", "AI / Agent", ["langchain"]),
    ("LangGraph", "AI / Agent", ["langgraph"]),
    ("Prompt 工程", "AI / Agent", ["prompt 工程", "prompt工程", "提示词"]),
    ("模型微调", "AI / Agent", ["微调", "fine-tune", "finetune", "lora"]),
    ("MCP", "AI / Agent", ["mcp"]),
    ("Milvus", "AI / Agent", ["milvus"]),
    ("Qdrant", "AI / Agent", ["qdrant"]),
    ("向量检索", "AI / Agent", ["向量检索", "向量数据库", "embedding"]),
    ("PyTorch", "AI / Agent", ["pytorch"]),
    ("TensorFlow", "AI / Agent", ["tensorflow"]),
    ("NLP", "AI / Agent", ["nlp", "自然语言处理"]),
    ("机器学习", "AI / Agent", ["机器学习", "machine learning"]),
    ("多智能体", "AI / Agent", ["多智能体", "multi-agent", "multi agent"]),
    ("Function Calling", "AI / Agent", ["function calling", "工具调用"]),
    ("vLLM", "AI / Agent", ["vllm"]),
    ("vLLM", "AI / Agent", ["vllm"]),
    ("Transformer", "AI / Agent", ["transformer"]),
    # 数据存储
    ("SQL", "数据存储", ["sql"]),
    ("MySQL", "数据存储", ["mysql"]),
    ("PostgreSQL", "数据存储", ["postgresql", "postgres"]),
    ("Redis", "数据存储", ["redis"]),
    ("MongoDB", "数据存储", ["mongodb"]),
    ("Elasticsearch", "数据存储", ["elasticsearch", "es 搜索", "elasticsearch 分词"]),
    ("SQLAlchemy", "数据存储", ["sqlalchemy"]),
    ("数据库", "数据存储", ["数据库"]),
    ("分库分表", "数据存储", ["分库分表"]),
    ("索引优化", "数据存储", ["索引优化", "explain", "执行计划"]),
    # 云原生
    ("Linux", "云原生", ["linux"]),
    ("Docker", "云原生", ["docker"]),
    ("Kubernetes", "云原生", ["kubernetes", "k8s"]),
    ("CI/CD", "云原生", ["ci/cd", "github actions", "jenkins"]),
    ("Git", "云原生", ["git"]),
    ("Nginx", "云原生", ["nginx"]),
    ("AWS", "云原生", ["aws"]),
    ("阿里云", "云原生", ["阿里云"]),
    ("Shell", "云原生", ["shell", "bash"]),
    # 计算机基础
    ("数据结构", "计算机基础", ["数据结构"]),
    ("算法", "计算机基础", ["算法"]),
    ("计算机网络", "计算机基础", ["计算机网络", "tcp", "http 协议"]),
    ("操作系统", "计算机基础", ["操作系统"]),
    ("并发编程", "计算机基础", ["并发编程", "并发"]),
    ("多线程", "计算机基础", ["多线程"]),
    ("单元测试", "计算机基础", ["单元测试", "pytest", "junit"]),
    ("性能优化", "计算机基础", ["性能优化", "性能调优", "压测"]),
    ("系统设计", "计算机基础", ["系统设计", "架构设计"]),
    ("项目管理", "计算机基础", ["项目管理", "敏捷"]),
    ("沟通协作", "计算机基础", ["沟通协作", "团队协作", "跨团队"]),
]

# Remove accidental duplicate while keeping order
_seen: set[str] = set()
SKILL_LIBRARY = [s for s in SKILL_LIBRARY if not (s[0] in _seen or _seen.add(s[0]))]

CATEGORY_ORDER = ["后端", "前端", "AI / Agent", "数据存储", "云原生", "计算机基础"]

SKILL_NAMES = [s[0] for s in SKILL_LIBRARY]
_SKILL_META = {name: {"category": cat, "aliases": aliases} for name, cat, aliases in SKILL_LIBRARY}


@lru_cache(maxsize=512)
def _alias_pattern(alias: str) -> re.Pattern[str]:
    escaped = re.escape(alias)
    if re.match(r"^[A-Za-z0-9]", alias) and re.search(r"[A-Za-z0-9]$", alias):
        # letter boundaries keep "java" from matching "javascript" while letting "python3" match
        return re.compile(rf"(?<![A-Za-z]){escaped}(?![A-Za-z])", re.IGNORECASE)
    return re.compile(escaped, re.IGNORECASE)


def extract_skills(text: str) -> dict[str, dict[str, Any]]:
    """Return {skill: {category, hits, evidence[]}} found in free text."""
    found: dict[str, dict[str, Any]] = {}
    if not text:
        return found
    for name in SKILL_NAMES:
        meta = _SKILL_META[name]
        hits = 0
        evidence: list[str] = []
        for alias in meta["aliases"]:
            for match in _alias_pattern(alias).finditer(text):
                hits += 1
                if len(evidence) < 2:
                    start = max(0, match.start() - 16)
                    end = min(len(text), match.end() + 20)
                    snippet = re.sub(r"\s+", " ", text[start:end]).strip()
                    if snippet not in evidence:
                        evidence.append(snippet)
        if hits:
            found[name] = {
                "name": name,
                "category": meta["category"],
                "hits": hits,
                "evidence": evidence,
            }
    return found


# ---------------------------------------------------------------------------
# Contact & structure parsing
# ---------------------------------------------------------------------------

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:(?:\+?86[-\s]?)?1[3-9]\d[-\s]?\d{4}[-\s]?\d{4})")
LINK_RE = re.compile(r"(?:https?://[^\s，,；;）)]+|(?:github\.com|gitee\.com|linkedin\.com|juejin\.cn|zhihu\.com)/[^\s，,；;）)]+)", re.IGNORECASE)

SECTION_KEYWORDS: list[tuple[str, list[str]]] = [
    ("summary", ["个人简介", "自我评价", "个人总结", "求职意向", "职业概述", "summary", "profile", "objective", "about me"]),
    ("education", ["教育背景", "教育经历", "教育信息", "education"]),
    ("experience", ["实习经历", "工作经历", "工作经验", "工作背景", "实践经历", "experience", "employment", "internship"]),
    ("projects", ["项目经历", "项目经验", "项目实践", "projects", "project experience", "project"]),
    ("skills", ["专业技能", "技能特长", "技能清单", "技术栈", "个人技能", "skills", "technical skills"]),
    ("awards", ["获奖情况", "荣誉奖项", "荣誉证书", "证书", "awards", "honors", "certifications"]),
]

_PUNCT = re.compile(r"[，。；;,.!?！？]")
_BULLET_MARK = re.compile(r"^\s*(?:[-*•·▪◦●○‧]|\d{1,2}[.、)）]|[（(]\d{1,2}[)）])\s*")


def _normalize_heading(line: str) -> str:
    text = line.strip()
    text = re.sub(r"^#{1,6}\s*", "", text)
    text = re.sub(r"^[一二三四五六七八九十]+[、.．]\s*", "", text)
    text = re.sub(r"^\d+[、.．)）]\s*", "", text)
    text = text.strip("【】[]（）()<>《》:： 　")
    return text.strip().lower()


def _detect_section(line: str) -> str | None:
    raw = line.strip()
    if not raw or len(raw) > 26:
        return None
    norm = _normalize_heading(raw)
    if not norm or _PUNCT.search(raw.rstrip("：:")):
        return None
    for key, words in SECTION_KEYWORDS:
        for word in words:
            if norm == word or (len(norm) <= len(word) + 6 and norm.startswith(word)):
                return key
    return None


def extract_contact(text: str) -> dict[str, Any]:
    emails = EMAIL_RE.findall(text)
    phones = [re.sub(r"[-\s]", "", p) for p in PHONE_RE.findall(text)]
    links: list[str] = []
    for link in LINK_RE.findall(text):
        link = link.rstrip(".,;")
        if link not in links:
            links.append(link)
    return {
        "email": emails[0] if emails else None,
        "phone": phones[0] if phones else None,
        "links": links[:5],
    }


def split_sections(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current = "other"
    for line in text.splitlines():
        key = _detect_section(line)
        if key:
            current = key
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def extract_bullets(text: str) -> list[dict[str, str]]:
    """Pull achievement bullets from experience / project sections (fallback: whole doc)."""
    sections = split_sections(text)
    bullets: list[dict[str, str]] = []

    def collect(section_key: str) -> list[str]:
        body = sections.get(section_key, "")
        if not body:
            return []
        lines = [ln for ln in body.splitlines() if ln.strip()]
        marked = [ln for ln in lines if _BULLET_MARK.match(ln)]
        source = marked if marked else [ln for ln in lines if len(ln.strip()) >= 12 and not ln.strip().endswith("：")]
        return [_BULLET_MARK.sub("", ln).strip() for ln in source]

    for key in ("experience", "projects"):
        for b in collect(key):
            if 10 <= len(b) <= 260:
                bullets.append({"text": b, "section": key})

    if not bullets:
        line_marked = [ln for ln in text.splitlines() if _BULLET_MARK.match(ln) and len(ln.strip()) >= 12]
        for ln in line_marked:
            bullets.append({"text": _BULLET_MARK.sub("", ln).strip(), "section": "other"})
    return bullets


STRONG_VERB_RE = re.compile(
    r"^(?:主导|设计|实现|搭建|开发|构建|重构|优化|提升|降低|减少|缩短|推动|落地|解决|独立|完成|编写|维护|引入|封装|沉淀|"
    r"梳理|排查|定位|上线|交付|制定|拆解|抽象|改造|扩展|集成|部署|监控|分析|产出|获得|发表|带队|领导|参与设计|"
    r"built|led|designed|implemented|developed|optimized|created|improved|reduced|launched|migrated|automated|delivered)",
    re.IGNORECASE,
)
WEAK_VERB_RE = re.compile(r"^(?:负责|参与|协助|帮助|配合|主要做|做一些)")
QUANT_RE = re.compile(r"(?:\d+(?:\.\d+)?\s*(?:%|％|倍|万|亿|ms|s|秒|qps|tps|人|次|个|条|台|天|小时|分|项|份|篇|行|\+))|(?:(?:提升|降低|减少|缩短|增长|节省|覆盖|支撑|服务|处理|超过|累计|达到|约)\s*\d)")
GRADE_TABLE = [(85, "优秀", "A"), (70, "良好", "B"), (55, "待提升", "C"), (0, "需重写", "D")]


def parse_resume(content: str) -> dict[str, Any]:
    text = content or ""
    skills = extract_skills(text)
    sections = split_sections(text)
    bullets = extract_bullets(text)
    contact = extract_contact(text)
    quantified = sum(1 for b in bullets if QUANT_RE.search(b["text"]) or re.search(r"\d", b["text"]))
    strong = sum(1 for b in bullets if STRONG_VERB_RE.match(b["text"]))
    return {
        "contact": contact,
        "sections": {k: (v[:1200] if isinstance(v, str) else v) for k, v in sections.items()},
        "section_keys": [k for k in sections if k != "other" and sections[k]],
        "skills": list(skills.values()),
        "bullets": bullets,
        "stats": {
            "chars": len(text),
            "lines": len(text.splitlines()),
            "bullet_count": len(bullets),
            "quantified_bullets": quantified,
            "quantified_ratio": round(quantified / len(bullets), 2) if bullets else 0,
            "strong_verb_bullets": strong,
            "strong_verb_ratio": round(strong / len(bullets), 2) if bullets else 0,
            "skill_count": len(skills),
        },
    }


# ---------------------------------------------------------------------------
# ATS audit (8 dimensions, 100 points)
# ---------------------------------------------------------------------------


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def audit_resume(content: str, parsed: dict[str, Any] | None = None) -> dict[str, Any]:
    parsed = parsed or parse_resume(content)
    stats = parsed["stats"]
    sections = parsed["sections"]
    contact = parsed["contact"]
    skills = parsed["skills"]
    bullets = parsed["bullets"]

    # 1. 基本信息 (10)
    contact_score = (5 if contact["email"] else 0) + (3 if contact["phone"] else 0) + (2 if contact["links"] else 0)

    # 2. 职业概述 (10)
    summary = sections.get("summary", "")
    summary_len = len(summary)
    if summary_len >= 60:
        summary_score = 10
    elif summary_len >= 20:
        summary_score = 7
    elif summary_len > 0:
        summary_score = 4
    else:
        summary_score = 0

    # 3. 量化成果 (20)
    ratio = stats["quantified_ratio"]
    metrics_score = round(20 * _clamp(ratio / 0.6, 0, 1), 1) if bullets else 0

    # 4. 行动动词 (15)
    verb_ratio = stats["strong_verb_ratio"]
    verb_score = round(15 * _clamp(verb_ratio / 0.85, 0, 1), 1) if bullets else 0

    # 5. 技能清晰度 (10)
    skill_count = stats["skill_count"]
    skills_score = round(_clamp(skill_count * (10 / 15), 0, 10), 1)
    if "skills" not in parsed.get("section_keys", []) and skill_count > 0:
        skills_score = round(max(0, skills_score - 3), 1)

    # 6. 经历深度 (15)
    depth_score = round(_clamp(len(bullets) * 1.25, 0, 15), 1)
    if not any(k in parsed.get("section_keys", []) for k in ("experience", "projects")):
        depth_score = round(min(depth_score, 5), 1)

    # 7. 版式与长度 (10)
    chars = stats["chars"]
    fmt = 0.0
    fmt += 5 if 500 <= chars <= 4000 else 2
    fmt += 3 if len(parsed.get("section_keys", [])) >= 4 else 1
    long_bullets = sum(1 for b in bullets if len(b["text"]) > 110)
    fmt -= min(4, long_bullets * 2)
    avg_len = sum(len(b["text"]) for b in bullets) / len(bullets) if bullets else 0
    if bullets and avg_len <= 80:
        fmt += 2
    format_score = round(_clamp(fmt, 0, 10), 1)

    # 8. 关键词密度 (10)
    keyword_score = round(_clamp(skill_count * 0.4, 0, 10), 1)

    dims_raw = [
        ("contact", "基本信息", contact_score, 10, "邮箱 / 电话 / 作品链接的完整度"),
        ("summary", "职业概述", summary_score, 10, "是否有一段指向目标岗位的概述"),
        ("metrics", "量化成果", metrics_score, 20, f"{stats['quantified_bullets']}/{stats['bullet_count']} 条要点含数字或结果"),
        ("verbs", "行动动词", verb_score, 15, f"{stats['strong_verb_bullets']}/{stats['bullet_count']} 条要点以强动词开头"),
        ("skills", "技能清晰度", skills_score, 10, f"识别到 {skill_count} 项技术关键词"),
        ("depth", "经历深度", depth_score, 15, f"共 {stats['bullet_count']} 条经历 / 项目要点"),
        ("format", "版式与长度", format_score, 10, f"全文 {chars} 字，{len(parsed.get('section_keys', []))} 个标准模块"),
        ("keywords", "关键词密度", keyword_score, 10, "技术名词的丰富度与命中率"),
    ]
    dimensions = [
        {"key": k, "label": label, "score": round(score, 1), "max": mx, "comment": comment}
        for k, label, score, mx, comment in dims_raw
    ]
    total = int(round(sum(d["score"] for d in dimensions)))
    total = int(_clamp(total, 0, 100))
    grade = next((g for g in GRADE_TABLE if total >= g[0]), GRADE_TABLE[-1])

    issues: list[dict[str, str]] = []
    strengths: list[str] = []
    iid = 0

    def add_issue(severity: str, title: str, detail: str, fix: str) -> None:
        nonlocal iid
        iid += 1
        issues.append({"id": f"issue-{iid}", "severity": severity, "title": title, "detail": detail, "fix": fix})

    if not contact["email"] or not contact["phone"]:
        add_issue("high", "联系方式不完整", "HR 无法通过简历直接联系你，ATS 解析也可能丢失信息。", "在简历顶部写明手机号与邮箱，格式保持纯文本，不要放进图片或页眉。")
    else:
        strengths.append("联系方式完整，ATS 可直接解析")
    if not contact["links"]:
        add_issue("low", "缺少作品链接", "没有 GitHub / 博客 / 作品集链接，技术能力缺少可验证证据。", "补充 GitHub、技术博客或在线 Demo 链接，并确保链接可访问。")

    if bullets and ratio < 0.6:
        add_issue(
            "high" if ratio < 0.25 else "medium",
            "量化成果不足",
            f"经历与项目要点中仅 {stats['quantified_bullets']}/{stats['bullet_count']} 条包含数字或结果。",
            "用「动作 + 对象 + 方法 + 结果」改写每条要点，至少补充耗时、QPS、提升比例或覆盖用户数等可验证指标。",
        )
    elif bullets:
        strengths.append(f"量化表现好：{round(ratio * 100)}% 的经历要点带数据结果")

    if bullets and verb_ratio < 0.8:
        weak = sum(1 for b in bullets if WEAK_VERB_RE.match(b["text"]))
        add_issue(
            "medium",
            "行动动词偏弱",
            f"{weak} 条要点以「负责 / 参与 / 协助」开头，个人贡献不够突出。",
            "把「负责」换成「主导 / 设计 / 实现 / 优化」，明确你独立完成的部分与决策。",
        )
    elif bullets:
        strengths.append("表述以强行动动词开头，贡献清晰")

    if "summary" not in parsed.get("section_keys", []) or summary_len < 20:
        add_issue("medium", "缺少职业概述 / 求职意向", "招聘方在前 10 秒内看不到你的目标岗位与核心优势。", "在个人信息下方加 2–3 句概述：目标岗位 + 最高匹配的 3–4 项能力 + 一段量化经历。")
    else:
        strengths.append("有明确的职业概述，方向感清晰")

    if skill_count < 5:
        add_issue("medium", "技能关键词不足", f"仅识别到 {skill_count} 项技术关键词，岗位关键词命中率会偏低。", "在「专业技能」区按语言、框架、中间件、工程化分类列出你真实掌握的技能，与目标 JD 用词保持一致。")
    else:
        strengths.append(f"技术栈清晰：识别到 {skill_count} 项关键词，覆盖 {len({s['category'] for s in skills})} 个方向")

    if len(bullets) < 6:
        add_issue("medium", "经历描述偏少", f"目前只有 {len(bullets)} 条经历 / 项目要点，难以支撑能力判断。", "每个项目写 3–4 条要点：背景与目标、你的方案、关键难点、量化结果。")
    if long_bullets:
        add_issue("low", "部分要点过长", f"{long_bullets} 条要点超过 110 字，容易被 HR 跳过。", "每条要点控制在 1–2 行内，把细节留到面试展开。")
    if keyword_score < 6:
        add_issue("low", "技术关键词密度偏低", "简历中的技术名词较少，ATS 关键词检索命中率受限。", "对照目标 JD，把真实做过的技术栈和业务名词自然地写入经历要点。")

    if not issues:
        strengths.append("整体结构完整，暂无高优先级问题")

    severity_rank = {"high": 0, "medium": 1, "low": 2}
    issues.sort(key=lambda i: severity_rank[i["severity"]])

    return {
        "score": total,
        "grade": grade[1],
        "grade_code": grade[2],
        "dimensions": dimensions,
        "issues": issues,
        "strengths": strengths[:6],
        "stats": stats,
        "summary": f"ATS 综合得分 {total} 分（{grade[1]}），共发现 {len(issues)} 个可改进项，其中高优先级 {sum(1 for i in issues if i['severity'] == 'high')} 个。",
    }


# ---------------------------------------------------------------------------
# JD parsing & matching
# ---------------------------------------------------------------------------

BONUS_HINTS = ("加分", "优先", "plus", "bonus", "锦上添花")
REQ_VERBS = re.compile(r"(?:熟悉|掌握|精通|了解|具备|扎实的?|良好的?|擅长|要求)([^\n，。,；;、]{2,22})")


def parse_job(description: str, title: str = "") -> dict[str, Any]:
    text = description or ""
    # Split by line and sentence so a line like "熟悉 A、B；了解 C 者优先" is classified correctly.
    clauses = [c.strip() for c in re.split(r"[\n；;。]", text) if c.strip()]
    bonus_clauses = [c for c in clauses if any(h in c.lower() for h in BONUS_HINTS)]
    core_clauses = [c for c in clauses if c not in bonus_clauses]
    all_skills = extract_skills(text)
    core_skills = extract_skills("\n".join(core_clauses))
    bonus_skills = extract_skills("\n".join(bonus_clauses))

    skill_rows = []
    for name, info in all_skills.items():
        skill_rows.append(
            {
                "name": name,
                "category": info["category"],
                "required": name in core_skills,
                "bonus": name in bonus_skills and name not in core_skills,
                "hits": info["hits"],
            }
        )
    skill_rows.sort(key=lambda s: (not s["required"], -s["hits"], s["name"]))

    keywords: list[str] = []
    for m in REQ_VERBS.finditer(text):
        phrase = m.group(1).strip(" 　：:等")
        phrase = re.sub(r"(相关)?(经验|能力|者|背景)$", "", phrase).strip()
        if 2 <= len(phrase) <= 16 and phrase not in keywords and not any(phrase == s["name"] for s in skill_rows):
            keywords.append(phrase)

    if "实习" in text or "intern" in text.lower():
        seniority = "实习"
    elif any(w in text for w in ("应届", "校招", "校园招聘", "毕业生", "2027", "2026")):
        seniority = "校招"
    elif re.search(r"[3-9]\s*[-~～至]\s*\d+\s*年", text):
        seniority = "社招 · 3 年以上"
    elif "1-3" in text or "1—3" in text:
        seniority = "社招 · 1–3 年"
    else:
        seniority = "不限"

    tracks = domain_tracks(text)

    return {
        "skills": skill_rows,
        "required": [s["name"] for s in skill_rows if s["required"]],
        "bonus": [s["name"] for s in skill_rows if s["bonus"]],
        "keywords": keywords[:10],
        "seniority": seniority,
        "tracks": tracks,
    }


DOMAIN_TRACKS: dict[str, list[str]] = {
    "AI / Agent": ["agent", "智能体", "大模型", "llm", "rag", "langchain", "langgraph", "prompt", "提示词", "向量", "mcp", "vllm", "多智能体"],
    "后端": ["后端", "服务端", "微服务", "高并发", "分布式", "api", "接口", "架构"],
    "前端": ["前端", "react", "vue", "typescript", "javascript", "css", "页面", "交互"],
    "全栈": ["全栈", "前后端"],
    "数据": ["数据分析", "数仓", "etl", "spark", "flink", "bi", "指标体系"],
    "测试": ["测试", "自动化测试", "测开"],
    "运维 / DevOps": ["运维", "devops", "k8s", "kubernetes", "docker", "ci/cd"],
    "客户端": ["客户端", "android", "ios", "鸿蒙", "flutter"],
    "嵌入式": ["嵌入式", "单片机", "rtos", "驱动", "c++"],
}


def domain_tracks(text: str) -> list[str]:
    low = (text or "").lower()
    return [track for track, keys in DOMAIN_TRACKS.items() if any(k in low for k in keys)]


GAP_ADVICE = {
    "后端": "补一条使用 {skill} 的项目要点：写清接口规模、吞吐与优化结果；没有实战可在 GitHub 放一个最小可运行 Demo。",
    "前端": "做一个使用 {skill} 的可访问页面或交互组件，把性能指标（LCP / 包体积）写进项目结果。",
    "AI / Agent": "在现有项目里增加 {skill} 的落地环节（如 RAG 召回评估、Agent 工具调用），并记录评测数据。",
    "数据存储": "在项目中补充 {skill} 的使用场景：表结构 / 索引设计、缓存命中率或慢查询优化数据。",
    "云原生": "把项目用 {skill} 容器化或接入 CI，写清构建耗时、镜像体积或部署稳定性的变化。",
    "计算机基础": "结合一个项目讲清 {skill} 的具体应用（如并发模型、TCP 调优），而不是只列名词。",
}


def match_resume_job(resume_content: str, job_description: str, job_parsed: dict[str, Any] | None = None) -> dict[str, Any]:
    jp = job_parsed or parse_job(job_description)
    resume_skills = extract_skills(resume_content)
    required = jp["required"]
    bonus = jp["bonus"]
    matched_req = [s for s in required if s in resume_skills]
    missing_req = [s for s in required if s not in resume_skills]
    matched_bonus = [s for s in bonus if s in resume_skills]
    missing_bonus = [s for s in bonus if s not in resume_skills]
    # natural reading order: language → framework → storage → tooling
    matched_req.sort(key=lambda n: SKILL_NAMES.index(n) if n in SKILL_NAMES else 999)
    missing_req.sort(key=lambda n: SKILL_NAMES.index(n) if n in SKILL_NAMES else 999)

    coverage = len(matched_req) / len(required) if required else 0.6
    bonus_cov = (len(matched_bonus) / len(bonus)) if bonus else 0.7
    all_jd = required + bonus
    kw_cov = (len([s for s in all_jd if s in resume_skills]) / len(all_jd)) if all_jd else 0.5

    jd_tracks = jp.get("tracks") or domain_tracks(job_description)
    resume_tracks = domain_tracks(resume_content)
    if jd_tracks:
        overlap = [t for t in jd_tracks if t in resume_tracks]
        domain_score = len(overlap) / len(jd_tracks)
    else:
        overlap = []
        domain_score = 0.55

    score = round(55 * coverage + 15 * bonus_cov + 15 * kw_cov + 15 * domain_score)
    score = int(_clamp(score, 0, 97))

    if score >= 80:
        verdict = "高度匹配，建议优先投递"
        tone = "excellent"
    elif score >= 65:
        verdict = "较为匹配，定制简历后投递"
        tone = "good"
    elif score >= 45:
        verdict = "有一定差距，可以冲刺"
        tone = "stretch"
    else:
        verdict = "匹配度较低，建议补充项目或换岗"
        tone = "low"

    def skill_row(name: str, status: str) -> dict[str, Any]:
        info = resume_skills.get(name) or _SKILL_META.get(name)
        cat = info["category"] if isinstance(info, dict) and "category" in info else _SKILL_META.get(name, {}).get("category", "其他")
        return {
            "skill": name,
            "category": cat,
            "status": status,
            "evidence": (resume_skills.get(name) or {}).get("evidence", [None])[0] if name in resume_skills else None,
        }

    matched = [skill_row(s, "matched") for s in matched_req] + [skill_row(s, "bonus_matched") for s in matched_bonus]
    gaps = []
    for s in missing_req:
        cat = _SKILL_META.get(s, {}).get("category", "后端")
        gaps.append({"skill": s, "importance": "必备", "category": cat, "advice": GAP_ADVICE.get(cat, GAP_ADVICE["后端"]).format(skill=s)})
    for s in missing_bonus:
        cat = _SKILL_META.get(s, {}).get("category", "后端")
        gaps.append({"skill": s, "importance": "加分", "category": cat, "advice": GAP_ADVICE.get(cat, GAP_ADVICE["后端"]).format(skill=s)})

    dimensions = [
        {"key": "hard", "label": "硬技能匹配", "score": round(55 * coverage, 1), "max": 55, "comment": f"{len(matched_req)}/{len(required)} 项必备技能命中" if required else "JD 未列出明确技能，按通用方向评估"},
        {"key": "bonus", "label": "加分项覆盖", "score": round(15 * bonus_cov, 1), "max": 15, "comment": f"{len(matched_bonus)}/{len(bonus)} 项加分技能命中" if bonus else "JD 未标注加分项"},
        {"key": "keywords", "label": "关键词覆盖", "score": round(15 * kw_cov, 1), "max": 15, "comment": f"{len([s for s in all_jd if s in resume_skills])}/{len(all_jd)} 个 JD 关键词出现在简历中"},
        {"key": "domain", "label": "方向相关度", "score": round(15 * domain_score, 1), "max": 15, "comment": ("方向重合：" + "、".join(overlap)) if overlap else ("JD 方向：" + ("、".join(jd_tracks) if jd_tracks else "通用"))},
    ]

    missing_names = missing_req + [s for s in missing_bonus if s not in missing_req]
    summary = (
        f"岗位明确要求 {len(required)} 项技能，简历命中 {len(matched_req)} 项（覆盖率 {round(coverage * 100)}%），"
        f"缺少 {len(missing_req)} 项必备技能" + (f"与 {len(missing_bonus)} 项加分技能。" if missing_bonus else "。")
    )

    return {
        "score": score,
        "verdict": verdict,
        "tone": tone,
        "summary": summary,
        "dimensions": dimensions,
        "matched": matched,
        "gaps": gaps,
        "missing_required": missing_req,
        "missing_bonus": missing_bonus,
        "matched_required": matched_req,
        "matched_bonus": matched_bonus,
        "suggested_keywords": missing_names[:8],
        "coverage": round(coverage, 2),
        "track_overlap": overlap,
    }


# ---------------------------------------------------------------------------
# Resume tailoring (local templates; LLM upgrades prose when configured)
# ---------------------------------------------------------------------------


def _trim(text: str, limit: int = 58) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def build_tailor(resume_content: str, resume_parsed: dict[str, Any], audit: dict[str, Any], job: dict[str, Any], match: dict[str, Any]) -> dict[str, Any]:
    bullets = resume_parsed.get("bullets", [])
    exp_bullets = [b["text"] for b in bullets if b["section"] in ("experience", "projects")]
    missing = match.get("missing_required", [])
    matched = match.get("matched_required", [])
    target_role = job.get("title") or "目标岗位"

    # 1. headline
    headline = f"建议把求职意向明确为「{target_role}」，并让概述、技能区、项目要点都围绕它展开。"

    # 2. summary rewrite
    exp_bullets = [b["text"] for b in bullets if b["section"] in ("experience", "projects")]
    edu_lines = [l.strip() for l in resume_parsed.get("sections", {}).get("education", "").splitlines() if len(l.strip()) > 4]
    edu_line = _trim(next((l for l in edu_lines if any(k in l for k in ("大学", "学院", "本科", "硕士", "博士"))), edu_lines[0] if edu_lines else ""), 42)
    top_matched = "、".join(matched[:4]) if matched else "核心技能"
    best_quant = next((b for b in exp_bullets if (QUANT_RE.search(b) or re.search(r"\d", b)) and STRONG_VERB_RE.match(b)), None)
    best_line = _trim(best_quant, 54) if best_quant else f"具备 {top_matched} 的项目实践经验"
    summary_rewrite = (
        f"{'求职意向：' + target_role + '。' if target_role else ''}"
        f"{edu_line + '。' if edu_line else ''}"
        f"熟悉 {top_matched}；{best_line}。"
    ).strip()

    # 3. keyword additions
    keyword_additions = []
    for s in missing[:5]:
        keyword_additions.append(
            {
                "keyword": s,
                "where": "专业技能 + 项目经历",
                "reason": "JD 必备技能，当前简历未出现；如真实掌握请补充，否则先完成一个小项目再写入。",
            }
        )
    for s in match.get("missing_bonus", [])[:3]:
        keyword_additions.append(
            {"keyword": s, "where": "专业技能（加分项）", "reason": "JD 明确加分技能，能显著提升筛选通过率。"}
        )

    # 4. bullet rewrites: pick weak or non-quantified bullets
    candidates = []
    for b in exp_bullets:
        weak = bool(WEAK_VERB_RE.match(b))
        no_number = not (QUANT_RE.search(b) or re.search(r"\d", b))
        score = (2 if weak else 0) + (1 if no_number else 0)
        if score > 0:
            candidates.append((score, b, weak, no_number))
    candidates.sort(key=lambda x: -x[0])

    def _hints_for(bullet: str) -> tuple[str, list[str]]:
        """Pick rewrite hints that fit the bullet content instead of a fixed rotation."""
        if any(k in bullet for k in ("前端", "页面", "组件", "React", "Vue", "TypeScript", "UI", "体验")):
            return "组件懒加载与首屏性能优化", ["首屏耗时 / 包体积 / 交互帧率", "组件复用率 / 首屏耗时"]
        if any(k in bullet for k in ("检索", "搜索", "召回", "Elasticsearch", "RAG", "向量")):
            return "检索链路调优与重排策略", ["Top-K 召回命中率 / 平均查询耗时", "召回命中率 / 响应耗时"]
        if any(k in bullet for k in ("测试", "覆盖率", "用例", "质量")):
            return "补齐回归用例并接入持续集成", ["测试覆盖率 / 线上缺陷率", "用例数 / 故障恢复时间"]
        if any(k in bullet for k in ("队列", "异步", "吞吐", "并发", "调度")):
            return "异步化与批量处理改造", ["吞吐量 / 任务平均耗时", "吞吐 / P99 延迟"]
        if any(k in bullet for k in ("部署", "Docker", "CI", "Kubernetes", "K8s", "运维")):
            return "容器化与流水线自动化", ["部署耗时 / 镜像体积", "发布频率 / 故障恢复时间"]
        return "缓存、异步化或索引层面的优化", ["接口平均响应时间 / QPS", "缓存命中率 / 慢查询数量"]

    bullet_rewrites = []
    for idx, (_, original, weak, no_number) in enumerate(candidates[:3]):
        rewritten = original
        why_parts = []
        if weak:
            if rewritten.startswith("负责"):
                rewritten = "主导" + rewritten[2:]
            elif rewritten.startswith("参与"):
                rewritten = "深度参与并负责核心模块：" + rewritten[2:]
            elif rewritten.startswith(("协助", "帮助")):
                rewritten = "独立承担模块开发：" + rewritten[2:]
            why_parts.append("把弱动词换成能体现主导权的强动词")
        action_hint, metric_hints = _hints_for(original)
        if no_number:
            rewritten = rewritten.rstrip("。；;") + f"，通过{action_hint}，使{metric_hints[idx % len(metric_hints)]}改善 <填入真实比例>%。"
            why_parts.append("补充「方法 + 可验证结果」，当前缺少数字支撑")
        kw_hint = missing[0] if missing else (job.get("parsed", {}).get("required") or ["核心框架"])[0]
        bullet_rewrites.append(
            {
                "original": original,
                "rewritten": rewritten,
                "why": "；".join(why_parts),
                "target_keyword": kw_hint,
                "metric_hint": metric_hints[0],
            }
        )
    if not bullet_rewrites and exp_bullets[:1]:
        bullet_rewrites.append(
            {
                "original": exp_bullets[0],
                "rewritten": exp_bullets[0],
                "why": "这条要点已经具备动作与结果，可继续补充与目标 JD 对应的技术名词。",
                "target_keyword": missing[0] if missing else (matched[0] if matched else ""),
                "metric_hint": "与 JD 对齐的技术指标",
            }
        )

    section_order = ["个人信息", "求职意向 / 职业概述", "核心技能", "实习 / 工作经历", "项目经历", "教育背景", "荣誉与证书"]

    dos = [
        f"把 JD 必备的 {('、'.join(missing[:3]) if missing else '、'.join(matched[:3])) if (missing or matched) else '核心技能'} 放到技能区第一行。",
        "每条经历要点保持「动作 + 对象 + 方法 + 结果」四要素，控制在两行内。",
        "按目标岗位重排项目顺序，把最相关的项目放最前。",
        "导出为单栏 PDF，文件名使用「姓名-岗位-学校/年限」格式。",
    ]
    donts = [
        "不要罗列未真正掌握的技能，面试会被逐层追问。",
        "不要用「精通」描述所有技能，区分「熟悉 / 掌握 / 了解」。",
        "不要在简历中放照片、身份证号等无关隐私信息。",
        "不要把同一段项目描述原样投递所有岗位。",
    ]

    return {
        "headline": headline,
        "summary_rewrite": summary_rewrite,
        "keyword_additions": keyword_additions[:8],
        "bullet_rewrites": bullet_rewrites,
        "section_order": section_order,
        "dos": dos,
        "donts": donts,
        "summary": f"为「{job.get('company', '')} · {target_role}」生成 {len(bullet_rewrites)} 条要点改写与 {len(keyword_additions[:8])} 个关键词建议。",
    }


# ---------------------------------------------------------------------------
# Interview coach
# ---------------------------------------------------------------------------

SKILL_QUESTIONS: dict[str, list[tuple[str, str, str]]] = {
    "Python": [
        ("Python 的 GIL 是什么？它对 CPU 密集型和 IO 密集型任务分别意味着什么？", "先给定义，再分别举多线程 / 多进程 / asyncio 的适用场景。", "基础"),
        ("asyncio 的事件循环是如何调度协程的？什么情况下一个 await 会阻塞整个循环？", "围绕事件循环、任务队列、同步阻塞调用展开。", "进阶"),
    ],
    "FastAPI": [
        ("FastAPI 的依赖注入是怎么工作的？你如何用它管理数据库会话与鉴权？", "从 Depends、依赖作用域、use_cache、Sub-dependencies 回答。", "基础"),
        ("FastAPI 中同步路由和 async 路由混用会有什么问题？", "同步函数跑在线程池；async 路由里调用阻塞 IO 会卡住事件循环。", "进阶"),
    ],
    "Java": [
        ("说说 HashMap 的底层结构与扩容机制，JDK 8 做了哪些优化？", "数组 + 链表 + 红黑树、扩容阈值、头插改尾插。", "基础"),
        ("Java 线程池的核心参数与任务提交后的执行流程是什么？", "corePoolSize、队列、maximumPoolSize、拒绝策略。", "基础"),
        ("synchronized 与 ReentrantLock 的区别？AQS 的核心思想是什么？", "从可重入、公平性、条件变量、CAS + state 回答。", "进阶"),
    ],
    "Spring Boot": [
        ("Spring Boot 自动配置的原理是什么？", "SpringBootApplication、EnableAutoConfiguration、ImportSelector、条件注解。", "进阶"),
        ("Spring 中事务失效的常见场景有哪些？", "自调用、非 public、异常被吞、传播行为、回滚规则。", "进阶"),
    ],
    "Redis": [
        ("缓存穿透、击穿、雪崩分别是什么？你的解决方案是什么？", "分别对应布隆过滤器 / 互斥重建或逻辑过期 / 过期时间打散 + 熔断降级。", "基础"),
        ("Redis 分布式锁怎么实现？如何保证锁的原子性和续期？", "SET NX PX、唯一标识、Lua 释放、Redlock 争议、看门狗。", "进阶"),
        ("Redis 为什么快？单线程模型下如何保证高吞吐？", "内存 + IO 多路复用 + 高效数据结构 + 避免上下文切换。", "基础"),
    ],
    "MySQL": [
        ("一条慢 SQL 你会怎么排查？EXPLAIN 里重点看哪些字段？", "type、key、rows、Extra（Using filesort / index）、索引选择性。", "基础"),
        ("什么是事务隔离级别？MVCC 是如何实现的？", "Undo Log、ReadView、隐藏列、当前读 vs 快照读。", "进阶"),
        ("联合索引的最左前缀原则是什么？什么情况下会索引失效？", "函数运算、隐式转换、前导模糊查询、范围断掉后续列。", "基础"),
    ],
    "Docker": [
        ("Docker 镜像分层是怎么工作的？如何减小镜像体积？", "UnionFS、每层只读、多阶段构建、缓存利用、alpine/distroless。", "基础"),
        ("容器和虚拟机的区别？Kubernetes 中 Pod 的作用是什么？", "共享内核 vs Hypervisor；Pod 是最小调度单元，共享网络与存储卷。", "基础"),
    ],
    "Kubernetes": [
        ("Pod 从创建到 Running 经历哪些阶段？探针有什么作用？", "Pending → ContainerCreating → Running；liveness / readiness / startup。", "进阶"),
    ],
    "LangGraph": [
        ("LangGraph 和 LangChain 的 Chain 有什么区别？状态机如何驱动多智能体协作？", "StateGraph、节点与条件边、checkpointer、human-in-the-loop。", "进阶"),
    ],
    "LangChain": [
        ("RAG 的完整链路是什么？召回效果差你会如何优化？", "切分、embedding、向量检索 + BM25、rerank、上下文压缩、评测集。", "基础"),
    ],
    "RAG": [
        ("RAG 的完整链路是什么？召回效果差你会如何优化？", "切分、embedding、向量检索 + BM25、rerank、上下文压缩、评测集。", "基础"),
        ("如何评估 RAG 的效果？召回率和答案忠实度分别怎么测？", "构建 QA 评测集、命中率@K、MRR、faithfulness、answer relevance。", "进阶"),
    ],
    "Agent": [
        ("一个 Agent 的工具调用失败或陷入循环，你如何在工程上兜底？", "超时重试、最大步数、状态检查点、人机确认、幂等性设计。", "进阶"),
        ("多智能体系统如何划分职责？如何避免信息在链路中丢失？", "按专业分工、共享上下文结构、结构化输出、显式交接字段。", "挑战"),
    ],
    "多智能体": [
        ("多智能体系统如何划分职责？如何避免信息在链路中丢失？", "按专业分工、共享上下文结构、结构化输出、显式交接字段。", "挑战"),
    ],
    "大模型": [
        ("如何降低大模型应用的幻觉？线上如何做效果评测？", "RAG 约束、结构化输出、校验器、评测集、回归监控。", "进阶"),
    ],
    "TypeScript": [
        ("TypeScript 中 unknown 和 any 的区别？泛型约束如何提升类型安全？", "类型收窄、extends 约束、keyof、条件类型。", "基础"),
    ],
    "React": [
        ("React 的闭包陷阱（stale closure）如何产生？useEffect 依赖数组如何正确使用？", "函数组件每次渲染捕获当次状态；函数式更新、useRef、依赖声明。", "进阶"),
    ],
    "SQLAlchemy": [
        ("SQLAlchemy 2.0 异步 ORM 的会话生命周期怎么管理？为什么不能跨协程共享 Session？", "AsyncSession 绑定连接与事务状态、依赖注入 per-request、expire_on_commit。", "进阶"),
    ],
    "Elasticsearch": [
        ("倒排索引是什么？中文分词如何选型？如何设计分片与查询？", "term → posting list；IK 分词；分片数、相关性打分 BM25。", "基础"),
    ],
    "高并发": [
        ("面向高并发场景，你会从哪些层面做优化？", "缓存、异步化、限流降级、水平扩展、数据库读写分离与分库分表。", "进阶"),
    ],
    "分布式": [
        ("分布式系统里如何保证接口幂等？", "唯一键 / 去重表、Redis SETNX、状态机 + 乐观锁、消息去重。", "进阶"),
    ],
    "消息队列": [
        ("如何保证消息不丢失、不重复消费？", "生产确认、持久化、手动 ACK、消费幂等、死信队列。", "进阶"),
    ],
    "Linux": [
        ("线上服务 CPU 飙高或内存泄漏，你会用哪些命令排查？", "top / htop、vmstat、iostat、free、jstack / py-spy、/proc。", "基础"),
    ],
    "计算机网络": [
        ("TCP 三次握手、四次挥手为什么需要这些次数？TIME_WAIT 的作用是什么？", "同步双方序列号、全双工关闭、2MSL 等待、延迟报文处理。", "基础"),
    ],
    "操作系统": [
        ("进程和线程的区别？虚拟内存与页表如何工作？", "地址空间、调度单位、上下文切换、分页与缺页中断。", "基础"),
    ],
    "算法": [
        ("手写一道高频题：最长不含重复字符的子串，并分析时间空间复杂度。", "滑动窗口 + 哈希表，O(n) 时间。", "基础"),
    ],
}


def _tech_question(skill: str, category: str) -> tuple[str, str, str]:
    bank = SKILL_QUESTIONS.get(skill)
    if bank:
        return bank[0]
    fallback = {
        "question": f"请结合项目讲清你在 {skill} 上的实践深度：具体解决过什么问题？踩过哪些坑？如果重新设计会怎么改？",
        "hint": "按「场景 — 方案 — 权衡 — 结果 — 复盘」展开，重点说清你的个人决策。",
        "difficulty": "基础" if category in ("计算机基础", "后端", "前端") else "进阶",
    }
    return fallback["question"], fallback["hint"], fallback["difficulty"]


def build_interview_questions(
    resume_parsed: dict[str, Any], job: dict[str, Any], match: dict[str, Any], limit: int = 14
) -> list[dict[str, Any]]:
    questions: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(category: str, question: str, hint: str, evidence: str | None, difficulty: str) -> None:
        key = question.strip()
        if key in seen:
            return
        seen.add(key)
        questions.append(
            {
                "category": category,
                "question": question,
                "hint": hint,
                "evidence": evidence,
                "difficulty": difficulty,
            }
        )

    # 1) project deep dives from achievements
    bullets = [b["text"] for b in resume_parsed.get("bullets", []) if b["section"] in ("experience", "projects")]
    deep = bullets[:3]
    for b in deep:
        add(
            "项目深挖",
            f"你在简历中写到「{_trim(b, 52)}」。请讲讲：当时的背景和目标是什么？你做了哪些关键决策？结果如何验证？",
            "STAR 结构：S 背景 → T 目标 → A 你的动作（技术选型、取舍、遇到的坑）→ R 用数据说明结果与复盘。",
            b,
            "进阶",
        )
    if not deep:
        add("项目深挖", "请挑一个你最有成就感的项目，完整讲讲你的角色、技术方案和结果。", "STAR 结构展开，突出你独立负责的部分与量化结果。", None, "基础")

    # 2) technical questions from matched skills, then missing ones
    target_skills = list(match.get("matched_required", []))[:4] + [s for s in match.get("missing_required", [])[:2]]
    if not target_skills:
        target_skills = [s["name"] for s in resume_parsed.get("skills", [])][:5]
    for skill in target_skills:
        q, hint, diff = _tech_question(skill, _SKILL_META.get(skill, {}).get("category", "后端"))
        evidence = f"关联 JD：{job.get('company', '')} {job.get('title', '')} 要求 {skill}" if skill in match.get("missing_required", []) else f"简历技能：{skill}"
        add("技术基础", q, hint, evidence, diff)
        # one more from bank if available and room
        bank = SKILL_QUESTIONS.get(skill, [])
        if len(bank) > 1 and len(questions) < limit - 5:
            q2, h2, d2 = bank[1]
            add("技术基础", q2, h2, evidence, d2)

    # 3) behavioral / job fit
    add(
        "行为面试",
        f"为什么选择 {job.get('company', '这家公司')} 的 {job.get('title', '这个岗位')}？你如何判断自己适配？",
        "从业务方向、岗位要求与个人能力交集说起，给 1–2 个具体证据，不要只谈公司名气。",
        None,
        "基础",
    )
    add(
        "行为面试",
        "请用 STAR 法则分享一次你在团队中推动技术方案落地的经历，遇到的最大阻力是什么？",
        "冲突真实一点：分歧在哪、你如何用数据或原型说服对方、最终结果如何。",
        None,
        "进阶",
    )
    add(
        "行为面试",
        "讲一次你失败或延期交付的经历：根本原因是什么？之后你建立了什么机制避免重演？",
        "避免甩锅，重点放在复盘与可复用的改进动作上。",
        None,
        "进阶",
    )

    # 4) reverse questions
    add(
        "反问环节",
        "团队目前最核心的技术挑战是什么？这个岗位入职后前 3 个月的核心目标是什么？",
        "体现你关注业务目标与成长，而不是只问薪资福利。",
        f"目标岗位：{job.get('company', '')} {job.get('title', '')}",
        "基础",
    )
    add(
        "反问环节",
        "团队的技术栈与协作流程是怎样的？新人是否有机会参与架构或关键项目决策？",
        "结合面试中听到的信息追问，展示你对岗位的真实兴趣。",
        None,
        "基础",
    )

    return questions[:limit]


# ---------------------------------------------------------------------------
# Action planner
# ---------------------------------------------------------------------------


def build_action_plan(audit: dict[str, Any], match: dict[str, Any], tailor: dict[str, Any], questions: list[dict[str, Any]], job: dict[str, Any]) -> dict[str, Any]:
    ats = audit.get("score", 0)
    match_score = match.get("score", 0)
    prep = 100 if len(questions) >= 12 else 80
    readiness = round(0.25 * ats + 0.5 * match_score + 0.25 * prep)
    readiness = int(_clamp(readiness, 0, 100))

    if readiness >= 80:
        verdict = "准备充分，可以直接投递并在 24 小时内完成首轮面试准备"
    elif readiness >= 65:
        verdict = "基础不错，按清单打磨 1–2 天后投递最佳"
    elif readiness >= 45:
        verdict = "存在明显短板，建议先补 1 个匹配项目再投递"
    else:
        verdict = "当前匹配度偏低，优先调整目标岗位或补充核心技能"

    priorities: list[dict[str, str]] = []
    for issue in audit.get("issues", [])[:3]:
        priorities.append(
            {
                "title": issue["title"],
                "action": issue["fix"],
                "impact": {"high": "高", "medium": "中", "low": "低"}.get(issue["severity"], "中"),
                "time": "30–45 分钟",
                "source": "简历诊断",
            }
        )
    for kw in tailor.get("keyword_additions", [])[:2]:
        priorities.append(
            {
                "title": f"补充关键词「{kw['keyword']}」",
                "action": kw["reason"],
                "impact": "高" if kw["reason"].startswith("JD 必备") else "中",
                "time": "1–2 小时",
                "source": "岗位匹配",
            }
        )
    priorities.append(
        {
            "title": "完成一轮模拟面试",
            "action": f"从 {len(questions)} 道题中挑出 5 道高频题，录音作答并复盘 STAR 结构是否完整。",
            "impact": "中",
            "time": "45 分钟",
            "source": "面试教练",
        }
    )

    plan = [
        {"day": 1, "focus": "修简历结构与技能区", "tasks": ["按建议顺序重排模块", "补充 JD 必备关键词（仅限真实掌握）", "重写职业概述"]},
        {"day": 2, "focus": "量化经历要点", "tasks": [f"改写 {len(tailor.get('bullet_rewrites', []))} 条要点", "每条补齐「动作 + 方法 + 结果」", "请同学交叉检查 10 分钟能否看懂"]},
        {"day": 3, "focus": "补齐短板技能", "tasks": [(g["advice"] if g else "") for g in match.get("gaps", [])[:2]] or ["整理项目中可量化的技术指标"]},
        {"day": 4, "focus": "技术面准备", "tasks": ["过一遍高频技术题", "为每个主打技能准备一个真实踩坑故事", "手写 1–2 道高频算法题"]},
        {"day": 5, "focus": "模拟面试", "tasks": ["限时 45 分钟模拟面试", "逐题录音复盘", "修正 2 个表达不清的项目点"]},
        {"day": 6, "focus": "投递与跟进", "tasks": [f"投递 {job.get('company', '目标公司')} {job.get('title', '目标岗位')}", "同步更新投递看板", "给已投递岗位设置跟进提醒"]},
        {"day": 7, "focus": "复盘与迭代", "tasks": ["记录面试反馈", "更新题库掌握状态", "调整下一轮投递策略"]},
    ]

    risks = []
    if match.get("missing_required"):
        risks.append(f"缺少 {len(match['missing_required'])} 项 JD 必备技能：{'、'.join(match['missing_required'][:4])}，面试大概率会被追问。")
    if audit.get("stats", {}).get("quantified_ratio", 0) < 0.45:
        risks.append("简历量化成果不足，容易被同背景候选人比下去。")
    if not risks:
        risks.append("暂无明显硬伤，注意面试中每个项目都要能讲清个人贡献与数据。")

    return {
        "readiness_score": readiness,
        "verdict": verdict,
        "priorities": priorities[:6],
        "plan": plan,
        "risks": risks,
        "summary": f"综合就绪度 {readiness}%：ATS {ats} 分，岗位匹配 {match_score} 分，面试题库 {len(questions)} 题。{verdict}。",
    }


# ---------------------------------------------------------------------------
# Category coverage for dashboard radar
# ---------------------------------------------------------------------------


def category_coverage(skills: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for cat in CATEGORY_ORDER:
        names = [s["name"] for s in skills if s.get("category") == cat]
        rows.append({"category": cat, "count": len(names), "skills": names[:8]})
    return rows