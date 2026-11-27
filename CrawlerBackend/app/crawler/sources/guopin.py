"""
国聘（iguopin.com）：国企/央企/事业单位公开招聘，requests 型

实测结论（2026-11）：
- 真实搜索接口在 API 域名 gp-api.iguopin.com（非 www.iguopin.com）
- 接口：POST /api/jobs/v1/recom-job，无需签名、无需登录，直接返回 JSON
  请求体：{"search":{"page":1,"page_size":20,"keyword":"关键词"},
          "recom":{"update_time":true,"company_nature":true,"hot_job":true}}
- 返回 data.list 为职位数组，字段（已实测核对）：
    job_name 岗位名称 / company_name 公司名称 / contents 完整JD
    min_wage / max_wage 月薪 / wage_unit_cn 薪资单位 / is_negotiable 是否面议
    education_cn 学历 / experience_cn 经验 / major_cn 专业
    nature_cn 性质(校招/社招) / category_cn 职位类别 / recruitment_type_cn 招聘类型
    district_list[0].area_cn 地区 / refresh_time 刷新时间 / job_id 职位ID
- 详情页：https://www.iguopin.com/job/detail?job_id={job_id}
"""
from app.crawler.base import BaseCrawler
from app.utils.jd_parse import split_jd
from app.utils.logger import get_logger

logger = get_logger("crawler.guopin")

SEARCH_API = "https://gp-api.iguopin.com/api/jobs/v1/recom-job"
DETAIL_URL = "https://www.iguopin.com/job/detail"


class GuopinCrawler(BaseCrawler):
    source_key = "guopin"
    source_name = "国聘"
    base_url = "https://www.iguopin.com"

    def crawl(self, keyword: str, city: str | None = None, page: int = 1, limit: int = 20) -> list[dict]:
        payload = {
            "search": {"page": page, "page_size": limit, "keyword": keyword},
            "recom": {"update_time": True, "company_nature": True, "hot_job": True},
        }
        try:
            resp = self.post(SEARCH_API, json=payload)
            data = resp.json()
        except Exception as exc:  # noqa: BLE001
            logger.error("国聘接口请求失败: %s", exc)
            return []

        items = data.get("data", {}).get("list", []) if isinstance(data, dict) else []
        return [self._parse_item(it) for it in items]

    def _parse_item(self, item: dict) -> dict:
        low = item.get("min_wage")
        high = item.get("max_wage")
        unit = item.get("wage_unit_cn") or ""
        if item.get("is_negotiable"):
            salary = "面议"
        elif low is not None and high is not None:
            salary = str(low) + "-" + str(high) + unit
        else:
            salary = None

        district = item.get("district_list") or []
        city = district[0].get("area_cn") if district else None

        tags = []
        for k in ("recruitment_type_cn", "nature_cn", "category_cn"):
            v = item.get(k)
            if v:
                tags.append(v)

        # contents 字段含完整 JD 正文，拆成职责段与要求段
        desc, requirements = split_jd(item.get("contents"))

        return self._make_jd(
            source_url=self._detail_url(item.get("job_id")),
            company_name=item.get("company_name"),
            job_title=item.get("job_name"),
            salary=salary,
            city=city,
            experience=item.get("experience_cn"),
            education=item.get("education_cn"),
            job_tags=tags,
            job_desc=desc,
            job_requirements=requirements,
            published_at=item.get("refresh_time") or item.get("update_time"),
        )

    @staticmethod
    def _detail_url(job_id) -> str | None:
        if not job_id:
            return None
        return DETAIL_URL + "?job_id=" + str(job_id)
