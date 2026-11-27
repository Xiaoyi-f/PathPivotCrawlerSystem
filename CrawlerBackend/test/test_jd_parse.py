"""
split_jd 工具测试

覆盖 JD 正文拆分的所有分支：空值、无分界、标准拆分、带符号标题、英文标题、必备技能
"""
from app.utils.jd_parse import split_jd


def test_empty_text_returns_none_none():
    assert split_jd(None) == (None, None)
    assert split_jd("") == (None, None)
    assert split_jd("   ") == (None, None)


def test_no_requirement_header_returns_all_as_desc():
    text = "负责后端开发\n参与架构设计"
    desc, req = split_jd(text)
    assert req is None
    assert "后端开发" in desc


def test_standard_split_desc_and_requirement():
    text = "岗位职责：\n1. 负责后端开发\n2. 参与架构设计\n\n任职要求：\n1. 本科以上\n2. 熟悉 Java"
    desc, req = split_jd(text)
    assert "负责后端开发" in desc
    assert "任职要求" not in desc
    assert "本科以上" in req
    assert "熟悉 Java" in req


def test_split_with_qualification_header():
    text = "职位描述\n负责产品设计\n任职资格\n熟悉需求分析"
    desc, req = split_jd(text)
    assert "产品设计" in desc
    assert "需求分析" in req


def test_split_with_bracket_wrapped_header():
    text = "【岗位职责】\n负责测试\n【任职要求】\n熟悉 Python"
    desc, req = split_jd(text)
    assert "负责测试" in desc
    assert "熟悉 Python" in req


def test_split_with_colon_suffix_header():
    text = "工作内容：\n负责运营\n岗位要求：\n本科学历"
    desc, req = split_jd(text)
    assert "负责运营" in desc
    assert "本科学历" in req


def test_required_skill_header_treated_as_requirement():
    text = "岗位职责\n负责大数据开发\n必备技能\n熟悉 Spark Flink"
    desc, req = split_jd(text)
    assert "负责大数据开发" in desc
    assert "Spark" in req


def test_english_headers():
    text = "Responsibilities\nBuild backend service\nQualifications\n5 years experience"
    desc, req = split_jd(text)
    assert "backend" in desc
    assert "experience" in req


def test_windows_line_ending_normalized():
    text = "岗位职责\r\n负责开发\r\n任职要求\r\n熟悉 Go"
    desc, req = split_jd(text)
    assert "负责开发" in desc
    assert "熟悉 Go" in req


def test_header_line_stripped_from_result():
    """标题行本身不应残留在拆分结果里"""
    text = "岗位职责\n负责后端开发\n任职要求\n熟悉 Java"
    desc, req = split_jd(text)
    assert "岗位职责" not in desc
    assert "任职要求" not in req
    assert "熟悉 Java" in req


def test_zhaopin_style_only_requirement_header():
    """只有「任职要求」标题、无「岗位职责」时，内容归要求段"""
    text = "任职要求：\n1、大专及以上学历\n2、3-5年Java经验"
    desc, req = split_jd(text)
    assert desc is None
    assert "大专" in req
    assert "任职要求" not in req


def test_recruit_requirement_header():
    """真实出现的「招聘要求」标题应命中要求段"""
    text = "岗位：后端工程师\n工作地点：天津\n招聘要求\n1. 教育背景 本科\n2. 熟悉 Spring"
    desc, req = split_jd(text)
    assert "后端工程师" in desc
    assert "本科" in req


def test_only_desc_header_no_requirement():
    """只有职责标题、无要求标题时，职责段取其后，要求段为空"""
    text = "岗位职责\n负责数据开发\n参与模型建设"
    desc, req = split_jd(text)
    assert req is None
    assert "数据开发" in desc
    assert "岗位职责" not in desc


def test_long_line_not_treated_as_header():
    """超过 12 字的正文行不应被误判为标题"""
    text = "岗位职责\n负责整个平台的架构设计与核心模块开发工作"
    desc, req = split_jd(text)
    assert req is None
    assert "架构设计" in desc


def test_numbered_header_prefix():
    """带中文序号前缀的标题（三、任职要求）应正确命中"""
    text = "一、岗位亮点\n这是亮点\n二、岗位职责\n负责开发\n三、任职要求\n熟悉 Java"
    desc, req = split_jd(text)
    assert "负责开发" in desc
    assert "熟悉 Java" in req
    assert "任职要求" not in req


def test_requirement_before_desc_without_req_header():
    """要求在前（无标题）、职责标题在后：职责标题后归 desc，其前归 req"""
    text = "1、大专及以上学历\n2、3-5年Java经验\n工作职责：\n1、负责后端开发\n2、参与架构设计"
    desc, req = split_jd(text)
    assert "负责后端开发" in desc
    assert "大专" in req
    assert "工作职责" not in desc


def test_trailing_blocks_cut_from_requirement():
    """任职要求之后的公司介绍/工商信息等尾部板块不应混入要求段"""
    text = (
        "工作内容：\n负责后端开发\n\n任职要求：\n1. 熟练掌握 Java\n2. 熟悉 Spring\n\n"
        "公司介绍\nBOSS直聘是一款在线招聘APP\n\n工商信息\n公司名称\n北京华品博睿网络技术有限公司\n\n"
        "工作地址\n北京朝阳区\n\n更多职位\n看过该职位的人还看了"
    )
    desc, req = split_jd(text)
    assert "负责后端开发" in desc
    assert "熟练掌握 Java" in req
    assert "熟悉 Spring" in req
    assert "公司介绍" not in req
    assert "工商信息" not in req
    assert "北京华品博睿" not in req
    assert "工作地址" not in req
    assert "更多职位" not in req
