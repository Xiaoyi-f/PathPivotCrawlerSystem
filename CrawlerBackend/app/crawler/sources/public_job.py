"""
中国公共招聘网 / 求职在线（job.mohrss.gov.cn）：requests + 正则解析 JSON 型

实测结论（2026-11）：
- 站点只用 HTTP 协议，HTTPS 会超时，故 base_url 用 http
- 列表页为服务端渲染，但职位数据不通过 CSS 节点，而是直接内嵌在隐藏字段
  <input name="findjoblist" value='[{...}]'> 中（JSON 数组），前端 JS 解析后渲染
  所以直接正则提取该 JSON 即可，无需 BeautifulSoup
- 字段为拼音编码（已实测核对）：
    aca112 岗位名称 / aab004 公司名称 / acb22a 职位描述
    acb241 最低月薪 / acb242 最高月薪
    area_  省份 / aab302 区县 / aca111_ 职业类别
    acb200 职位ID（详情页参数）/ s_aae395 发布日期
- 详情页：/cjobs/jobinfolist/cb21/showgw?id={acb200}

接口：
  GET http://job.mohrss.gov.cn/cjobs/jobinfolist/listJobinfolist?textfield=关键词&pageNo=页码
"""
import html
import json
import re

from app.crawler.base import BaseCrawler
from app.utils.jd_parse import split_jd
from app.utils.logger import get_logger

logger = get_logger("crawler.public_job")

SEARCH_URL = "http://job.mohrss.gov.cn/cjobs/jobinfolist/listJobinfolist"
DETAIL_URL = "http://job.mohrss.gov.cn/cjobs/jobinfolist/cb21/showgw"


class PublicJobCrawler(BaseCrawler):
    source_key = "public_job"
    source_name = "求职在线"
    base_url = "http://job.mohrss.gov.cn"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 政府站点偶发 403（接口直连被风控），补 Referer 头降低被拦概率
        self.headers = dict(self.headers)
        self.headers["Referer"] = "http://job.mohrss.gov.cn/"

    def crawl(self, keyword: str, city: str | None = None, page: int = 1, limit: int = 20) -> list[dict]:
        params = {"textfield": keyword, "pageNo": page}
        try:
            resp = self.get(SEARCH_URL, params=params)
        except Exception as exc:  # noqa: BLE001
            logger.error("求职在线请求失败: %s", exc)
            return []

        items = self._extract_items(resp.text)
        return [self._parse_item(it) for it in items[:limit]]

    @staticmethod
    def _extract_items(html_text: str) -> list[dict]:
        m = re.search(r'name="findjoblist"\s+value="([^"]+)"', html_text)
        if not m:
            return []
        raw = html.unescape(m.group(1))
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            return []
        return data if isinstance(data, list) else []

    def _parse_item(self, item: dict) -> dict:
        low = item.get("acb241")
        high = item.get("acb242")
        salary = None
        if low is not None and high is not None:
            salary = str(low) + "-" + str(high)

        province = item.get("area_") or ""
        district = item.get("aab302") or ""
        city = (province + district) if (province or district) else None

        tags = []
        if item.get("aca111_"):
            tags.append(item["aca111_"])

        # 岗位描述在 acb22a，拆成职责段与要求段
        desc, requirements = split_jd(item.get("acb22a"))

        return self._make_jd(
            source_url=self._detail_url(item.get("acb200")),
            company_name=item.get("aab004"),
            job_title=item.get("aca112"),
            salary=salary,
            city=city,
            job_tags=tags,
            job_desc=desc,
            job_requirements=requirements,
            published_at=item.get("s_aae395"),
        )

    @staticmethod
    def _detail_url(job_id) -> str | None:
        if not job_id:
            return None
        return DETAIL_URL + "?id=" + str(job_id)
