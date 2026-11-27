"""
JD 正文拆分工具

把一段完整 JD 正文拆成「职位描述（岗位职责）」与「任职要求」两段，
解决 job_requirements 字段始终为空、标题行残留、以及「标题：内容」同行丢失的问题

真实 JD 正文结构（实测总结）：
- 标题独占一行：岗位职责\\n负责开发\\n任职要求\\n熟悉 Java
- 标题与内容同行：岗位职责：负责开发\\n任职要求：熟悉 Java
- 带序号前缀：一、岗位亮点\\n二、岗位职责\\n三、任职要求
- 只有一侧标题、或完全无标题
"""
import re

# 职责段标题（命中即归入 job_desc）
DESC_HEADERS = (
    "岗位职责", "职位描述", "工作职责", "职责描述", "工作内容",
    "岗位描述", "职位简介", "岗位介绍", "工作概述", "主要职责",
    "岗位职责描述", "岗位亮点", "Responsibilities", "Job Description",
)

# 要求段标题（命中即归入 job_requirements，优先级高于职责段）
REQ_HEADERS = (
    "岗位任职要求", "任职要求", "任职资格", "岗位要求", "职位要求", "应聘要求", "招聘要求",
    "任职条件", "任职标准", "任职需求", "职位资格", "岗位资格", "应聘条件",
    "我们需要你", "你需要", "我们希望", "必备技能", "技能要求", "能力要求", "加分项",
    "Requirements", "Qualifications", "Job Requirements",
)

# 尾部板块标题（JD 正文结束后详情页紧跟的区块，独占一行），命中即截断其后内容，
# 避免把「公司介绍/工商信息/工作地址/更多职位」等无关板块混入任职要求段
STOP_HEADERS = (
    "公司介绍", "公司简介", "公司信息", "公司基本信息", "工商信息",
    "公司福利", "职位福利", "福利待遇", "工作地址",
    "更多职位", "看过该职位", "精选职位", "竞争力分析",
    "安全提示", "BOSS 安全提示", "查看全部",
)


def split_jd(text: str | None) -> tuple[str | None, str | None]:
    """
    拆分 JD 正文 -> (job_desc, job_requirements)

    规则
    - 以「要求类标题」为分界：其后为要求段，其前为职责段
    - 「职责类标题」用于在要求标题之前定位职责段起点（剥离其前引导文字）
    - 标题 token 本身（含序号前缀 / 包裹符号 / 冒号）不入正文
    - 只有一侧标题时，另一侧为空；无标题时整段归职责段
    """
    if not text or not text.strip():
        return None, None

    body = _normalize(text)
    if not body:
        return None, None

    req_pat = _header_pattern(REQ_HEADERS)
    desc_pat = _header_pattern(DESC_HEADERS)

    req_m = req_pat.search(body)
    if req_m:
        # 有要求标题：其后为要求段，其前为职责段
        req_body = body[req_m.end():]
        before = body[:req_m.start()]
        desc_m = desc_pat.search(before)
        desc_body = before[desc_m.end():] if desc_m else before
    else:
        desc_m = desc_pat.search(body)
        if desc_m:
            # 只有职责标题：其后为职责段，其前若为实质内容则归要求段
            # 覆盖「要求在前（无标题）→ 工作职责 → 职责内容」这类真实 JD 结构
            desc_body = body[desc_m.end():]
            prefix = body[:desc_m.start()].strip()
            req_body = prefix if prefix else None
        else:
            # 无任何标题：整段归职责段
            desc_body = body
            req_body = None

    req_body = _cut_trailing(req_body)
    return _clean(desc_body) or None, _clean(req_body) or None


def _header_pattern(headers: tuple) -> re.Pattern:
    """构造标题匹配正则：行首（可带序号/包裹符号）+ 标题词 + 可选冒号/空白"""
    # 长词优先，避免「岗位任职要求」被「任职要求」抢先匹配
    names = "|".join(re.escape(h) for h in sorted(headers, key=len, reverse=True))
    return re.compile(
        r"(?im)^[\s]*(?:[一二三四五六七八九十百\d]+[、.．,，:：\s]*)?"
        r"(?:[【】\[\]（）()]*)(?:" + names + r")[：:\s]*"
    ) # 返回正则编译对象


def _stop_pattern() -> re.Pattern:
    """构造尾部板块标题正则：独占一行的板块标题（可带冒号/空白）"""
    names = "|".join(re.escape(h) for h in sorted(STOP_HEADERS, key=len, reverse=True))
    return re.compile(r"(?im)^[\s]*(?:" + names + r")[：:\s]*$")


def _cut_trailing(body: str | None) -> str | None:
    """截断正文后续的详情页板块（公司介绍/工作地址等），避免混入要求段"""
    if not body:
        return body
    m = _stop_pattern().search(body)
    if m:
        return body[:m.start()]
    return body


def _normalize(text: str) -> str:
    """统一换行与空白，去掉首尾空行"""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _clean(text: str | None) -> str:
    """去首尾空白并压缩多余空行，None 返回空串"""
    if not text:
        return ""
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
