from __future__ import annotations

import json
import re
import shutil
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path


TOPIC_META = {
    "判断系统": {
        "question": "面对复杂经营现象，怎样形成可靠判断而不是追逐技巧？",
        "principle": "先定义问题、经营边界和可验证假设，再选择动作；工具只能提高处理效率，不能替代判断。",
        "inputs": ["经营现象", "最近动作", "链接阶段", "利润边界", "可验证数据"],
        "steps": ["命名问题", "拆分变量", "提出单一假设", "执行最小动作", "根据反馈更新判断"],
        "anti": ["同时修改多个变量", "把单条案例当成规则", "用工具输出代替经营判断"],
        "supplements": ["经验的价值在于补充条件和反例，而不是复制作者的操作顺序。", "复盘必须产出可验证的新假设，否则只是重复描述结果。"],
    },
    "链接生命周期": {
        "question": "怎样判断链接处于冷启动、成长、平稳、拓池还是衰败？",
        "principle": "链接状态由连续反馈形成；同一个动作放在不同阶段，含义和风险完全不同。",
        "inputs": ["上架时间", "曝光与花费趋势", "订单变化", "点击转化", "最近动作"],
        "steps": ["识别阶段", "判断变化来自探索还是衰败", "选择阶段目标", "控制单一动作", "观察状态迁移"],
        "anti": ["刚动作就下结论", "把所有掉量都当衰败", "对失去修复空间的链接持续投入"],
        "supplements": ["起量、稳定和衰败不是按天数机械划分，而是看反馈能否持续。", "链接进入新阶段后，上一阶段有效的动作可能转化为新的风险。"],
    },
    "流量机制": {
        "question": "怎样判断系统正在匹配、探索、拓池还是收缩流量？",
        "principle": "流量是系统对商品承接能力的连续试探，不是单靠出价即可购买的确定资源。",
        "inputs": ["曝光", "推广曝光占比", "花费速率", "点击率", "转化率"],
        "steps": ["判断流量方向", "识别流量宽度", "检查商品承接", "形成原因假设", "验证放大或收缩"],
        "anti": ["认为流量只由预算决定", "把自然流变化都归因于平台", "忽略价格和商品承接"],
        "supplements": ["付费流量能加速验证，但不能永久替代自然成交所需的商品匹配。", "流量扩大后数据变差，先判断人群变宽还是商品承接不足。"],
    },
    "精准与泛流量": {
        "question": "怎样判断商品需要精准流量还是能够承接泛流量？",
        "principle": "精泛没有绝对好坏，关键是商品类型、价格、利润和当前阶段能否承接对应人群。",
        "inputs": ["点击率", "转化率", "PPC", "商品类型", "客单与利润"],
        "steps": ["确定精度需求", "观察点击和转化组合", "排除价格与页面问题", "判断精泛变化", "选择流量动作"],
        "anti": ["把泛流量等同于垃圾流量", "只看转化率判断精度", "高毛商品盲目追求低价泛流量"],
        "supplements": ["低价、标品和强需求商品通常更能承接宽流量，高毛利或差异化商品更依赖匹配精度。", "精泛变化要用点击、转化、客单和利润共同确认。"],
    },
    "推广与投产": {
        "question": "怎样根据阶段、花费速率和利润边界调整推广？",
        "principle": "推广用于验证和放大经营结构，不能长期替代商品、价格与承接能力。",
        "inputs": ["预算", "出价", "限额", "投产目标", "花费速率", "真实利润"],
        "steps": ["计算损失边界", "明确推广目标", "选择一个主变量", "记录动作前基线", "按反馈调整"],
        "anti": ["不算利润就开车", "把投产当唯一目标", "用推广掩盖商品问题"],
        "supplements": ["推广目标应区分测款、拿量、稳量和盈利，不能用一个投产目标覆盖全部阶段。", "提预算、改出价和调投产必须拆开执行，否则无法判断结果来自哪个变量。"],
    },
    "数据诊断": {
        "question": "怎样把曝光、点击、转化、花费、订单和利润放在一起诊断？",
        "principle": "数据不是看单点高低，而是解释指标之间的联动、变化方向和经营含义。",
        "inputs": ["曝光", "点击率", "转化率", "花费", "订单", "客单", "退款退货"],
        "steps": ["先提出问题", "记录基线", "分层解释指标", "比较动作前后", "只保留被联动数据支持的判断"],
        "anti": ["只盯一个红色指标", "忽略样本量与时间窗口", "把后台新指标直接当长期规律"],
        "supplements": ["订单变化要拆成曝光、点击率和转化率的乘积关系，再追溯价格、流量和页面原因。", "店铺评分与链接数据属于不同层级，不能用一个评分解释所有流量变化。"],
    },
    "商品内功": {
        "question": "商品表达怎样同时影响系统识别和消费者转化？",
        "principle": "主图、标题、规格、详情和评价不是装修，而是商品被识别、被理解和被选择的结构。",
        "inputs": ["主图", "标题", "SKU", "详情", "评价", "竞品表达"],
        "steps": ["明确识别方向", "检查成交结构", "检查决策阻力", "核对目标人群", "先修承接再放大流量"],
        "anti": ["只换图不改商品结构", "用低价替代承接", "把评价和售后问题留到断流后处理"],
        "supplements": ["主图负责建立第一识别，SKU与详情负责降低成交阻力，评价负责降低风险感知。", "页面优化必须围绕目标人群的选择理由，而不是追求单项视觉变化。"],
    },
    "设计研发": {
        "question": "怎样在运营前设计出可表达、可成交的商品差异？",
        "principle": "商品差异、客单结构和供应链能力在运营前已经决定了链接的大部分上限。",
        "inputs": ["目标人群", "使用场景", "功能与款式", "供应链", "SKU结构"],
        "steps": ["确定非价格化理由", "设计真实差异", "建立SKU梯度", "验证差异可表达", "再选择流量方式"],
        "anti": ["用运营补救没有差异的产品", "只有供应链优势却无法表达", "先开车再决定卖给谁"],
        "supplements": ["可经营的差异必须同时满足真实存在、容易表达和消费者愿意付费。", "SKU设计应服务于客单和选择路径，而不是简单增加规格数量。"],
    },
    "定价利润": {
        "question": "怎样在价格、投产、单量和最终利润之间建立可持续关系？",
        "principle": "价格是经营结构，不是孤立数字；所有流量动作最终都必须回到真实成本和现金利润。",
        "inputs": ["成本", "售价", "毛利", "客单", "退款退货", "推广花费"],
        "steps": ["计算真实成本", "确定保本投产", "判断价格带", "设计SKU与客单", "同时观察单量和利润"],
        "anti": ["只追单量", "只看后台投产", "用永久低价换短期起量"],
        "supplements": ["后台投产不是最终利润，必须扣除商品、退款、履约和经营成本。", "价格调整会同时改变人群、转化、流量宽度和利润，不能只看销量变化。"],
    },
    "选品类目与竞争": {
        "question": "怎样判断一个商品或赛道是否值得继续投入？",
        "principle": "先判断需求、竞争、供应链和差异空间，再讨论推广技巧。",
        "inputs": ["需求强度", "竞品", "价格带", "供应链", "差异空间"],
        "steps": ["判断进入空间", "识别竞品获胜原因", "确认自己的成交理由", "小规模验证", "失败时及时换方向"],
        "anti": ["先学开车再选品", "只看销量榜跟款", "没有优势却进入纯价格战"],
        "supplements": ["竞品销量只能证明需求存在，不能证明自己具备相同的成交理由。", "进入赛道前应先确认供应链、差异表达和可承受的获客成本。"],
    },
    "活动与行业周期": {
        "question": "怎样区分活动、季节和行业波动与链接自身问题？",
        "principle": "活动与平台入口是时效变量，能放大阶段结果，但不能替代链接的长期经营能力。",
        "inputs": ["活动目标", "活动价格", "行业季节", "平台规则", "库存履约"],
        "steps": ["明确活动目的", "区分短期流量与长期能力", "计算履约风险", "标注时效变量", "活动后检查健康状态"],
        "anti": ["把活动当长期增长", "为了资源位突破利润边界", "忽略库存、退款和售后"],
        "supplements": ["活动带来的订单要区分短期价格刺激与长期人群沉淀。", "活动结束后的流量、转化和售后状态，才决定这次放量是否真正有效。"],
    },
    "风险与经营边界": {
        "question": "什么时候继续测试，什么时候暂停、止损或放弃？",
        "principle": "测试必须增加判断信息；一旦损失越界或无法获得新信息，就应停止。",
        "inputs": ["车损上限", "货损上限", "时间窗口", "店铺风险", "停止条件"],
        "steps": ["写清损失边界", "定义继续条件", "执行最小测试", "检查是否增加信息", "触线即停止"],
        "anti": ["亏损后用更大投入证明自己", "没有停止条件", "把高风险案例编译成通用SOP"],
        "supplements": ["止损不是否定商品，而是停止不能继续增加有效信息的投入。", "任何高风险测试都要预先写清资金、时间和店铺安全边界。"],
    },
}

TOPIC_KEYWORDS = {
    "判断系统": ["判断力", "工具", "复盘", "焦虑", "运营问题", "方法论"],
    "链接生命周期": ["冷启动", "起链接", "衰败", "断流", "沉淀", "链接阶段"],
    "流量机制": ["流量", "曝光", "匹配", "探索", "拓池", "自然流"],
    "精准与泛流量": ["精准", "泛流量", "精泛", "人群"],
    "推广与投产": ["投产", "推广", "直通车", "全站", "出价", "限额", "花费"],
    "数据诊断": ["数据", "点击率", "转化率", "指标", "报表", "诊断", "DSR", "领航分", "评分"],
    "商品内功": ["主图", "标题", "详情", "评价", "SKU", "商品内功"],
    "设计研发": ["研发", "设计", "款式", "功能", "供应链", "差异化"],
    "定价利润": ["定价", "价格", "利润", "毛利", "成本", "客单"],
    "选品类目与竞争": ["选品", "类目", "赛道", "竞品", "竞争"],
    "活动与行业周期": ["活动", "大促", "淡季", "旺季", "春节", "行业"],
    "风险与经营边界": ["止损", "风险", "风控", "亏损", "边界", "放弃"],
}

CONCEPT_DEFS = {
    "冷启动": "新链接建立基础数据、系统识别和初始成交反馈的阶段。",
    "花费速率": "推广预算在单位时间内的消耗速度，用来观察竞争力和系统分配节奏。",
    "点击率": "点击量相对曝光量的比例，反映素材、价格与人群的共同吸引结果。",
    "转化率": "成交相对访问量的比例，反映流量匹配与商品承接的共同结果。",
    "投产比": "推广成交产出与推广花费的比值，必须与真实利润口径一起使用。",
    "保本投产": "收入覆盖商品、推广和经营成本时对应的投产水平。",
    "精准流量": "与商品需求、价格和卖点匹配度较高的流量。",
    "泛流量": "覆盖更广、匹配度和转化稳定性通常更弱的流量。",
    "精泛比例": "精准与泛流量在当前流量结构中的相对构成。",
    "匹配": "系统扩大可触达人群与曝光范围的过程。",
    "探索": "系统测试不同人群和流量方向、寻找可持续反馈的过程。",
    "拓池": "链接向更大或不同流量范围扩展的过程。",
    "衰败": "曝光、花费、转化或订单持续走弱且难以自行恢复的状态。",
    "限额": "控制计划最大消耗、节奏和风险的预算边界。",
    "定价": "根据成本、竞争、流量需求和利润目标确定售价。",
    "毛利": "成交收入扣除商品直接成本后的利润空间。",
    "客单价": "单笔订单的平均成交金额。",
    "SKU布局": "通过规格、价格梯度和表达引导消费者选择目标规格的结构。",
    "主图底稿": "决定商品视觉差异与系统识别方向的基础画面元素。",
    "竞品": "与当前商品争夺相似需求、价格带和流量的可比商品。",
    "赛道": "商品所处的需求、价格、人群与竞争范围。",
    "止损": "数据不支持继续投入时限制损失或停止错误动作。",
}

NOISE_MARKERS = (
    "关注公众号",
    "扫码",
    "私信",
    "直播",
    "日更",
    "预计阅读",
    "往期精选",
    "微信",
    "原创 ",
)


@dataclass(frozen=True)
class EvidenceItem:
    source_id: str
    source_type: str
    source_title: str
    source_url: str
    topic: str
    kind: str
    claim: str
    conditions: tuple[str, ...] = ()
    caveats: tuple[str, ...] = ()
    concepts: tuple[str, ...] = ()


@dataclass(frozen=True)
class EvidenceGroup:
    topic: str
    kind: str
    claim: str
    source_ids: tuple[str, ...]
    sources: tuple[EvidenceItem, ...]
    conditions: tuple[str, ...] = ()
    caveats: tuple[str, ...] = ()
    concepts: tuple[str, ...] = ()


def compact(text: str) -> str:
    return re.sub(r"\s+", "", re.sub(r"[，。！？、；：,.!?;:（）()\"“”'‘’`*_#>\[\]-]", "", text)).lower()


def char_bigrams(text: str) -> set[str]:
    value = compact(text)
    return {value[index : index + 2] for index in range(max(0, len(value) - 1))}


def similarity(left: str, right: str) -> float:
    a, b = char_bigrams(left), char_bigrams(right)
    if not a or not b:
        return 0.0
    overlap = len(a & b) / len(a | b)
    shared = sum(1 for term in CONCEPT_DEFS if term in left and term in right)
    return min(1.0, overlap + shared * 0.12)


def is_useful_claim(text: str) -> bool:
    value = text.strip()
    if len(compact(value)) < 10 or len(value) > 260:
        return False
    if any(marker.lower() in value.lower() for marker in NOISE_MARKERS):
        return False
    signals = (
        "是",
        "不是",
        "应该",
        "不要",
        "先",
        "再",
        "如果",
        "只有",
        "意味着",
        "说明",
        "导致",
        "取决于",
        "核心",
        "本质",
        "风险",
        "边界",
        "判断",
        "停止",
        "放弃",
    )
    return any(signal in value for signal in signals)


def infer_topic(text: str) -> str:
    scores = {
        topic: sum(text.lower().count(word.lower()) for word in words)
        for topic, words in TOPIC_KEYWORDS.items()
    }
    topic, score = max(scores.items(), key=lambda pair: pair[1])
    return topic if score else "判断系统"


def infer_concepts(text: str) -> tuple[str, ...]:
    return tuple(sorted(name for name in CONCEPT_DEFS if name.lower() in text.lower()))


def normalize_sources(
    video_results: list[dict], article_documents: list[dict]
) -> list[EvidenceItem]:
    items: list[EvidenceItem] = []
    for video in video_results:
        topic = video.get("topic") or infer_topic(
            f"{video.get('clarified_title', '')} "
            + " ".join(fact.get("statement", "") for fact in video.get("key_facts", []))
        )
        if topic == "其他运营问题":
            topic = "判断系统"
        for fact in video.get("key_facts", []):
            claim = fact.get("statement", "").strip()
            if not is_useful_claim(claim):
                continue
            items.append(
                EvidenceItem(
                    source_id=video["video_number"],
                    source_type="video",
                    source_title=video.get("clarified_title", video["video_number"]),
                    source_url=video.get("source", ""),
                    topic=topic,
                    kind=fact.get("kind", "判断"),
                    claim=claim,
                    caveats=tuple(filter(None, [fact.get("caveat", "")])),
                    concepts=infer_concepts(claim),
                )
            )
    for article in article_documents:
        topic = article.get("topic") or infer_topic(
            f"{article.get('title', '')} {' '.join(article.get('claims', []))}"
        )
        for claim in article.get("claims", []):
            claim = claim.strip()
            if not is_useful_claim(claim):
                continue
            items.append(
                EvidenceItem(
                    source_id=article["source_id"],
                    source_type="article",
                    source_title=article.get("title", article["source_id"]),
                    source_url=article.get("original_url", ""),
                    topic=topic,
                    kind=article.get("kind", "补充判断"),
                    claim=claim,
                    concepts=infer_concepts(claim),
                )
            )
    return items


def merge_evidence(items: list[EvidenceItem], threshold: float = 0.38) -> list[EvidenceGroup]:
    buckets: list[list[EvidenceItem]] = []
    for item in items:
        match = None
        for bucket in buckets:
            head = bucket[0]
            if head.topic == item.topic and similarity(head.claim, item.claim) >= threshold:
                match = bucket
                break
        (match if match is not None else buckets.append([item]))
        if match is not None:
            match.append(item)

    groups: list[EvidenceGroup] = []
    for bucket in buckets:
        representative = max(bucket, key=lambda item: (len(item.concepts), -len(item.claim)))
        sources = tuple(sorted(bucket, key=lambda item: item.source_id))
        groups.append(
            EvidenceGroup(
                topic=representative.topic,
                kind=representative.kind,
                claim=representative.claim,
                source_ids=tuple(sorted({item.source_id for item in bucket})),
                sources=sources,
                conditions=tuple(sorted({value for item in bucket for value in item.conditions})),
                caveats=tuple(sorted({value for item in bucket for value in item.caveats})),
                concepts=tuple(sorted({value for item in bucket for value in item.concepts})),
            )
        )
    return sorted(groups, key=lambda group: (group.topic, group.kind, group.claim))


def yaml_quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def safe_filename(value: str, limit: int = 64) -> str:
    return re.sub(r'[\\/:*?"<>|#\[\]]+', "-", value).strip(" .-")[:limit]


def source_lines(groups: list[EvidenceGroup], limit: int = 24) -> list[str]:
    seen: dict[str, EvidenceItem] = {}
    for group in groups:
        for source in group.sources:
            seen[source.source_id] = source
    videos = sorted(
        ((source_id, source) for source_id, source in seen.items() if source.source_type == "video")
    )
    articles = sorted(
        ((source_id, source) for source_id, source in seen.items() if source.source_type == "article")
    )
    selected = articles[: limit // 2] + videos[: limit - min(len(articles), limit // 2)]
    if len(selected) < limit:
        used = {source_id for source_id, _ in selected}
        selected.extend(
            pair for pair in sorted(seen.items()) if pair[0] not in used
        )
    lines = []
    for source_id, source in selected[:limit]:
        title = re.sub(
            r"\s*(?:7点半|每周四晚).*?(?:直播|###).*$|\s*###\s*$",
            "",
            source.source_title,
        ).strip()
        label = f"{source_id} {title}"
        lines.append(f"- [{label}]({source.source_url})" if source.source_url else f"- {label}")
    return lines


def topic_relevance(topic: str, claim: str) -> int:
    return sum(
        2 if keyword in claim[:28] else 1
        for keyword in TOPIC_KEYWORDS.get(topic, ())
        if keyword.lower() in claim.lower()
    )


def display_claim(claim: str) -> str:
    claim = claim.replace("**", "").strip()
    claim = re.sub(r"^(核心概念|核心判断|结论)[:：]\s*", "", claim)
    for prefix in ("讲者认为，", "讲者建议，", "讲者称，", "作者认为，", "作者建议，"):
        if claim.startswith(prefix):
            return claim[len(prefix) :]
    return claim


def is_publishable_claim(claim: str) -> bool:
    if len(compact(claim)) < 16:
        return False
    if claim.count("**") % 2:
        return False
    blocked = (
        "为什么",
        "其实根据我",
        "顶级卖家",
        "学院派",
        "前2年",
        "今年",
        "7点半",
        "直播",
        "###",
    )
    if any(value in claim for value in blocked):
        return False
    dependent_starts = (
        "因为",
        "而",
        "再",
        "这时候",
        "如果说",
        "如果第二天",
        "如果流量",
        "先设",
        "切完",
        "所以",
        "但是",
        "但",
        "那么",
        "要不要",
    )
    if claim.startswith(dependent_starts):
        return False
    useful_relations = (
        "本质",
        "核心",
        "如果",
        "只有",
        "先",
        "再",
        "不要",
        "应该",
        "应当",
        "建议",
        "需要",
        "必须",
        "不能",
        "可以",
        "可",
        "优先",
        "避免",
        "导致",
        "意味着",
        "取决于",
        "等于",
        "乘以",
        "影响",
        "反映",
    )
    return any(value in claim for value in useful_relations)


def is_publishable_group(group: EvidenceGroup) -> bool:
    if not is_publishable_claim(group.claim):
        return False
    if any(source.source_type == "video" for source in group.sources):
        return True
    claim = group.claim.strip()
    if re.match(r"^(?:\d+[.、]|[a-zA-Z][.)、])", claim):
        return False
    if any(value in claim for value in ("我", "你", "佣金", "举例", "案例中")):
        return False
    if "(" in claim or "（" in claim:
        return False
    return claim.endswith(("。", "；", ";"))


def select_groups(
    groups: list[EvidenceGroup],
    topic: str,
    limit: int = 18,
) -> list[EvidenceGroup]:
    ranked = sorted(
        (
            group
            for group in groups
            if topic_relevance(topic, group.claim) > 0
            and is_publishable_group(group)
            and any(source.source_type == "video" for source in group.sources)
        ),
        key=lambda group: (
            -topic_relevance(topic, group.claim),
            -len(group.source_ids),
            0 if group.kind in {"操作规则", "指标关系"} else 1,
            len(group.claim),
        ),
    )
    return ranked[:limit]


def select_evidence_groups(
    groups: list[EvidenceGroup],
    topic: str,
    limit: int = 18,
) -> list[EvidenceGroup]:
    keywords = TOPIC_KEYWORDS.get(topic, ())
    ranked = sorted(
        (
            group
            for group in groups
            if topic_relevance(topic, group.claim) > 0
            and (
                any(source.source_type == "video" for source in group.sources)
                or any(
                    source.source_type == "article"
                    and any(keyword.lower() in source.source_title.lower() for keyword in keywords)
                    for source in group.sources
                )
            )
        ),
        key=lambda group: (-topic_relevance(topic, group.claim), -len(group.source_ids)),
    )
    return ranked[:limit]


def claim_lines(groups: list[EvidenceGroup], limit: int = 18) -> list[str]:
    lines = []
    for group in groups[:limit]:
        line = f"- {display_claim(group.claim)}"
        additions = [*group.conditions, *group.caveats]
        if additions:
            line += f"（边界：{'；'.join(additions[:2])}）"
        lines.append(line)
    return lines


def cleanup_legacy_layers(root: Path) -> int:
    removed = 0
    for name in ("03-文稿", "05-公众号文章", "06-底层逻辑与SOP", "07-运营底层方法论", "_索引"):
        path = root / name
        if path.exists():
            shutil.rmtree(path)
            removed += 1
    for path in list(root.rglob("*.md")):
        if re.search(r" [23]\.md$", path.name):
            path.unlink()
            removed += 1
    return removed


def publish(groups: list[EvidenceGroup], root: Path) -> dict[str, int]:
    root.mkdir(parents=True, exist_ok=True)
    cleanup_legacy_layers(root)
    for name in ("01-关键问题", "02-系列文章/高频概念", "03-底层逻辑", "04-Skills", "05-SOP"):
        path = root / name
        if path.exists():
            shutil.rmtree(path)
        path.mkdir(parents=True)

    by_topic: dict[str, list[EvidenceGroup]] = defaultdict(list)
    for group in groups:
        by_topic[group.topic].append(group)

    question_links = []
    article_links = []
    logic_links = []
    skill_links = []
    sop_links = []
    topic_numbers = {topic: index for index, topic in enumerate(TOPIC_META, start=1)}

    for topic, topic_groups in sorted(by_topic.items(), key=lambda pair: topic_numbers.get(pair[0], 99)):
        meta = TOPIC_META.get(topic, TOPIC_META["判断系统"])
        number = topic_numbers.get(topic, 99)
        question_path = root / "01-关键问题" / f"Q-{number:02d}-{safe_filename(topic)}.md"
        article_path = root / "02-系列文章" / f"A-{number:02d}-{safe_filename(topic)}.md"
        logic_path = root / "03-底层逻辑" / f"L-{number:02d}-{safe_filename(topic)}.md"
        skill_path = root / "04-Skills" / f"SK-{number:02d}-{safe_filename(topic)}.md"
        sop_path = root / "05-SOP" / f"SOP-{number:02d}-{safe_filename(topic)}.md"

        common_frontmatter = [
            "---",
            f"title: {yaml_quote(meta['question'])}",
            f"topic: {yaml_quote(topic)}",
            "tags:",
            f"  - 拼多多运营/{topic}",
            "---",
            "",
        ]
        selected = select_groups(topic_groups, topic, 16)
        evidence = select_evidence_groups(topic_groups, topic, 20)
        question_lines = common_frontmatter + [
            f"# {meta['question']}",
            "",
            "## 核心判断",
            "",
            meta["principle"],
            "",
            "## 已合并的判断",
            "",
            *[f"- {value}" for value in meta["supplements"]],
            *claim_lines(selected, 8),
            "",
            "## 判断顺序",
            "",
            *[f"{index}. {step}" for index, step in enumerate(meta["steps"], start=1)],
            "",
            "## 反例与停止条件",
            "",
            *[f"- {item}" for item in meta["anti"]],
            "",
            "## 相关入口",
            "",
            f"- [[知识库/02-系列文章/{article_path.stem}|综合文章]]",
            f"- [[知识库/03-底层逻辑/{logic_path.stem}|底层逻辑]]",
            f"- [[知识库/04-Skills/{skill_path.stem}|诊断 Skill]]",
            f"- [[知识库/05-SOP/{sop_path.stem}|执行 SOP]]",
            "",
            "## 证据",
            "",
            *source_lines(evidence),
        ]
        question_path.write_text("\n".join(question_lines) + "\n", encoding="utf-8")

        stable = select_groups(
            [group for group in topic_groups if group.kind not in {"平台机制说法", "案例经验"}],
            topic,
            14,
        )
        temporal = select_groups(
            [group for group in topic_groups if group.kind in {"平台机制说法", "案例经验"}],
            topic,
            8,
        )
        article_lines = common_frontmatter + [
            f"# {topic}：从材料到判断",
            "",
            "> [!abstract]",
            f"> {meta['principle']}",
            "",
            "## 问题为什么容易判断错",
            "",
            f"这个问题容易被误判，是因为材料常把工具、案例和阶段结果混在一起。真正需要保留的不是某篇材料的叙述顺序，而是能够跨来源成立的条件关系。",
            "",
            "## 稳定判断",
            "",
            *[f"- {value}" for value in meta["supplements"]],
            *claim_lines(stable, 8),
            "",
            "## 诊断框架",
            "",
            *[
                f"- 观察{value}时，不单独下结论；必须与其余输入、链接阶段和动作前基线共同解释。"
                for value in meta["inputs"][:5]
            ],
            "",
            "## 时效观点与案例",
            "",
            *(claim_lines(temporal, 8) or ["- 当前没有足够材料形成独立时效判断。"]),
            "",
            "## 操作顺序",
            "",
            *[f"{index}. {step}" for index, step in enumerate(meta["steps"], start=1)],
            "",
            "## 不应保留的做法",
            "",
            *[f"- {item}" for item in meta["anti"]],
            "",
            "## 延伸",
            "",
            f"- [[知识库/01-关键问题/{question_path.stem}|关键问题]]",
            f"- [[知识库/05-SOP/{sop_path.stem}|执行 SOP]]",
            "",
            "## 证据",
            "",
            *source_lines(evidence),
        ]
        article_path.write_text("\n".join(article_lines) + "\n", encoding="utf-8")

        logic_lines = common_frontmatter + [
            f"# {topic}底层逻辑",
            "",
            meta["principle"],
            "",
            "## 关系",
            "",
            *[f"- {value}" for value in meta["supplements"]],
            *claim_lines(stable, 10),
            "",
            "## 使用边界",
            "",
            "- 数字阈值、活动入口和平台工具规则必须按当前后台重新核验。",
            "- 只有来源增加了条件、反例或证据时，才增加新段落。",
            "",
            "## 证据",
            "",
            *source_lines(evidence),
        ]
        logic_path.write_text("\n".join(logic_lines) + "\n", encoding="utf-8")

        skill_lines = common_frontmatter + [
            f"# {topic}诊断 Skill",
            "",
            "## 输入",
            "",
            *[f"- {item}" for item in meta["inputs"]],
            "",
            "## 执行",
            "",
            *[f"{index}. {step}" for index, step in enumerate(meta["steps"], start=1)],
            "",
            "## 反馈信号",
            "",
            "- 记录动作前后同口径指标。",
            "- 结果支持假设才保持或扩大；不支持则撤回并更新假设。",
            "",
            "## 停止条件",
            "",
            *[f"- {item}" for item in meta["anti"]],
        ]
        skill_path.write_text("\n".join(skill_lines) + "\n", encoding="utf-8")

        sop_lines = common_frontmatter + [
            f"# {topic} SOP",
            "",
            "## 适用输入",
            "",
            *[f"- {item}" for item in meta["inputs"]],
            "",
            "## 顺序",
            "",
            *[f"{index}. {step}" for index, step in enumerate(meta["steps"], start=1)],
            "",
            "## 检查",
            "",
            "- 是否只调整了一个主要变量。",
            "- 是否保留了足够观察窗口。",
            "- 是否触及利润、时间或店铺风险边界。",
        ]
        sop_path.write_text("\n".join(sop_lines) + "\n", encoding="utf-8")

        question_links.append(f"- [[知识库/01-关键问题/{question_path.stem}|{meta['question']}]]")
        article_links.append(f"- [[知识库/02-系列文章/{article_path.stem}|{topic}：从材料到判断]]")
        logic_links.append(f"- [[知识库/03-底层逻辑/{logic_path.stem}|{topic}底层逻辑]]")
        skill_links.append(f"- [[知识库/04-Skills/{skill_path.stem}|{topic}诊断 Skill]]")
        sop_links.append(f"- [[知识库/05-SOP/{sop_path.stem}|{topic} SOP]]")

    concept_groups: dict[str, list[EvidenceGroup]] = defaultdict(list)
    for group in groups:
        for concept in group.concepts:
            concept_groups[concept].append(group)
    concept_links = []
    concept_count = 0
    for concept, related in sorted(concept_groups.items(), key=lambda pair: (-len(pair[1]), pair[0])):
        if len({source_id for group in related for source_id in group.source_ids}) < 2:
            continue
        concept_count += 1
        path = root / "02-系列文章/高频概念" / f"C-{concept_count:02d}-{safe_filename(concept)}.md"
        concept_topic = max(
            {group.topic for group in related},
            key=lambda topic: sum(1 for group in related if group.topic == topic),
        )
        selected = select_groups(related, concept_topic, 10)
        neighbors = sorted({name for group in selected for name in group.concepts if name != concept})
        lines = [
            "---",
            f"title: {yaml_quote(concept)}",
            "tags:",
            "  - 拼多多运营/概念",
            "---",
            "",
            f"# {concept}",
            "",
            "## 工作定义",
            "",
            CONCEPT_DEFS[concept],
            "",
            "## 识别与影响",
            "",
            *claim_lines(selected, 10),
            "",
            "## 常见误判",
            "",
            f"- 把“{concept}”当成孤立指标，而不看阶段、商品类型和相邻指标。",
            f"- 只引用某个案例中的“{concept}”，却忽略其成立条件。",
            "",
            "## 相邻概念",
            "",
            *[f"- {name}" for name in neighbors[:8]],
            "",
            "## 证据",
            "",
            *source_lines(selected, 16),
        ]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        concept_links.append(f"- [[知识库/02-系列文章/高频概念/{path.stem}|{concept}]]")

    indexes = {
        root / "01-关键问题/index.md": ("关键问题", question_links),
        root / "02-系列文章/index.md": ("系列文章", article_links + ["", "## 高频概念", "", *concept_links]),
        root / "03-底层逻辑/index.md": ("底层逻辑", logic_links),
        root / "04-Skills/index.md": ("Skills", skill_links),
        root / "05-SOP/index.md": ("SOP", sop_links),
    }
    for path, (title, links) in indexes.items():
        path.write_text(f"# {title}\n\n" + "\n".join(links) + "\n", encoding="utf-8")

    home = [
        "---",
        'title: "拼多多经营判断库"',
        "tags:",
        "  - 拼多多运营",
        "---",
        "",
        "# 拼多多经营判断库",
        "",
        "这里不保存来源全文。视频与文章已经统一消化为问题、判断、概念和执行协议。",
        "",
        "## 使用入口",
        "",
        "- [[知识库/01-关键问题/index|关键问题]]",
        "- [[知识库/02-系列文章/index|系列文章与概念]]",
        "- [[知识库/03-底层逻辑/index|底层逻辑]]",
        "- [[知识库/04-Skills/index|Skills]]",
        "- [[知识库/05-SOP/index|SOP]]",
        "",
        "## 使用顺序",
        "",
        "1. 从关键问题进入，先确认阶段、利润和数据口径。",
        "2. 用系列文章理解完整因果链。",
        "3. 用概念页校准术语和边界。",
        "4. 用 Skill 与 SOP 执行并记录反馈。",
    ]
    (root / "00-入口.md").write_text("\n".join(home) + "\n", encoding="utf-8")
    return {
        "topics": len(by_topic),
        "groups": len(groups),
        "concepts": concept_count,
        "articles": len(article_links),
        "skills": len(skill_links),
    }


def extract_frontmatter(text: str, key: str) -> str:
    match = re.search(rf"^{re.escape(key)}:\s*[\"']?(.*?)[\"']?\s*$", text, re.M)
    if not match:
        return ""
    return match.group(1).strip().replace("\\\\", "\\").replace("\\_", "_")


def extract_article_claims(text: str) -> list[str]:
    body = re.sub(r"^---.*?---\s*", "", text, count=1, flags=re.S)
    bold = re.findall(r"\*\*(.+?)\*\*", body)
    candidates = list(bold)
    candidates.extend(
        sentence.strip()
        for paragraph in re.split(r"\n\s*\n", body)
        for sentence in re.split(r"(?<=[。！？])", paragraph)
        if 18 <= len(compact(sentence)) <= 110
    )
    useful = []
    seen = set()
    for candidate in candidates:
        candidate = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", candidate).strip(" -*#>\n")
        key = compact(candidate)
        if key in seen or not is_useful_claim(candidate):
            continue
        seen.add(key)
        score = 3 if candidate in bold else 0
        score += sum(
            1
            for signal in (
                "核心",
                "本质",
                "应该",
                "不要",
                "先",
                "再",
                "如果",
                "只有",
                "意味着",
                "取决于",
                "风险",
                "边界",
                "停止",
                "放弃",
            )
            if signal in candidate
        )
        useful.append((score, candidate))
    useful.sort(key=lambda pair: (-pair[0], len(pair[1])))
    return [candidate for _, candidate in useful[:8]]


def load_article_documents(source: Path) -> list[dict]:
    documents = []
    for path in sorted(source.glob("GZH-*.md")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        title = extract_frontmatter(text, "title") or path.stem
        claims = extract_article_claims(text)
        if not claims:
            continue
        documents.append(
            {
                "source_id": extract_frontmatter(text, "source_id") or path.stem[:8],
                "title": title,
                "original_url": extract_frontmatter(text, "original_url"),
                "topic": infer_topic(f"{title} {title} {title} {' '.join(claims)}"),
                "claims": claims,
            }
        )
    return documents


def load_video_documents(knowledge_root: Path) -> list[dict]:
    metadata: dict[str, dict[str, str]] = {}
    for path in (knowledge_root / "03-文稿").glob("V*.md"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        source_id = extract_frontmatter(text, "video_number") or path.name[:4]
        metadata[source_id] = {
            "title": extract_frontmatter(text, "title") or path.stem,
            "source": extract_frontmatter(text, "source"),
        }

    by_video: dict[str, dict] = {}
    for folder in ("_索引/稳定逻辑", "_索引/平台规则"):
        for path in (knowledge_root / folder).glob("[FT]-*.md"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            topic = extract_frontmatter(text, "topic") or infer_topic(text)
            kind = extract_frontmatter(text, "kind") or "判断"
            for section in re.finditer(r"^### (.+?)\n+(.*?)(?=^### |\Z)", text, re.M | re.S):
                claim = section.group(1).strip()
                sources = re.findall(r"(?:来源：|来源：)(V\d{3})", section.group(2))
                caveat_match = re.search(r"(?:限制：|边界：)(.+)", section.group(2))
                for source_id in sources:
                    data = by_video.setdefault(
                        source_id,
                        {
                            "video_number": source_id,
                            "clarified_title": metadata.get(source_id, {}).get("title", source_id),
                            "source": metadata.get(source_id, {}).get("source", ""),
                            "topic": topic,
                            "key_facts": [],
                        },
                    )
                    data["key_facts"].append(
                        {
                            "statement": claim,
                            "kind": kind,
                            "caveat": caveat_match.group(1).strip() if caveat_match else "",
                        }
                    )
    return list(by_video.values())


def load_video_evidence(source: Path) -> list[dict]:
    return json.loads(source.read_text(encoding="utf-8"))


def build_unified_knowledge(
    knowledge_root: Path,
    article_source: Path,
    video_evidence_source: Path,
) -> dict[str, int]:
    videos = load_video_evidence(video_evidence_source)
    articles = load_article_documents(article_source)
    items = normalize_sources(videos, articles)
    groups = merge_evidence(items)

    staging = knowledge_root.parent / f".{knowledge_root.name}-unified-staging"
    backup = knowledge_root.parent / f".{knowledge_root.name}-pre-unified"
    shutil.rmtree(staging, ignore_errors=True)
    shutil.rmtree(backup, ignore_errors=True)
    counts = publish(groups, staging)
    if knowledge_root.exists():
        knowledge_root.rename(backup)
    staging.rename(knowledge_root)
    shutil.rmtree(backup, ignore_errors=True)
    counts.update(
        {
            "video_sources": len(videos),
            "article_sources": len(articles),
            "evidence_items": len(items),
        }
    )
    return counts
