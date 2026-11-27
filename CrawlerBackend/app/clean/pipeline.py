"""
pandas 清洗流水线

参考 TechStack/pandas.py，把原始 JD 列表清洗成结构化数据：
去重 -> 空值填充 -> 字段标准化 -> 技能提取 -> 导出 CSV / JSON
"""
import re

import numpy as np
import pandas as pd

from app.storage.local import LocalStorage
from app.utils.logger import get_logger

logger = get_logger("clean.pipeline")

# 常见技能词库（可按需扩充，或后续接入 standard_term 标准词表）
SKILL_KEYWORDS = [
    "Python", "Java", "C++", "C#", "Go", "Golang", "Rust", "JavaScript",
    "TypeScript", "SQL", "MySQL", "Redis", "MongoDB", "PostgreSQL",
    "Spring", "SpringBoot", "Django", "Flask", "FastAPI", "Vue", "React",
    "Linux", "Docker", "Kubernetes", "Kafka", "RabbitMQ", "Elasticsearch",
    "Pandas", "NumPy", "PyTorch", "TensorFlow", "Hadoop", "Spark", "Flink",
    "爬虫", "机器学习", "深度学习", "数据分析", "微服务", "分布式",
]

# 标准 JD 字段（与 config.STANDARD_JD_FIELDS 对齐）
STD_COLUMNS = [
    "source", "source_name", "source_url", "company_name", "job_title",
    "salary", "city", "experience", "education", "job_tags",
    "job_desc", "job_requirements", "skills", "published_at", "crawled_at",
]


class CleaningPipeline:
    """把原始 JD 列表清洗成标准 DataFrame 并导出"""

    def __init__(self, storage: LocalStorage | None = None):
        self.storage = storage or LocalStorage()

    def clean(self, items: list[dict]) -> pd.DataFrame:
        """核心清洗流程，返回清洗后的 DataFrame"""
        if not items:
            logger.warning("清洗输入为空")
            return pd.DataFrame(columns=STD_COLUMNS)

        df = pd.DataFrame(items)

        # 1. 补齐缺失列（不同数据源字段可能不全）
        for col in STD_COLUMNS:
            if col not in df.columns:
                df[col] = None

        # 2. 去重：岗位名称 + 公司 + 链接 联合去重，保留首次出现
        before = len(df)
        df = df.drop_duplicates(subset=["job_title", "company_name", "source_url"])
        logger.info("去重：%d -> %d 条", before, len(df))

        # 3. 空值处理
        df["company_name"] = df["company_name"].fillna("未知")
        df["job_title"] = df["job_title"].fillna("").astype(str).str.strip()
        df["city"] = df["city"].fillna("未知")
        df["salary"] = df["salary"].fillna("面议")

        # 4. 字段标准化：去掉多余空白与换行
        for col in ("job_desc", "job_requirements"):
            df[col] = df[col].astype(str).str.strip().replace({"": None, "nan": None, "None": None})

        # 5. 技能提取（从职责 + 要求合并提取，避免 job_desc 为空时 skills 也空）
        df["skills"] = self._extract_skills_vectorized(df)

        # 6. 去掉空岗位名
        df = df[df["job_title"] != ""]

        return df[STD_COLUMNS]

    @staticmethod
    def _extract_skills(text: str | None) -> list[str]:
        """从 JD 描述中按词库提取技能标签"""
        if not text or pd.isna(text):
            return []
        found = []
        for skill in SKILL_KEYWORDS:
            if skill.lower() in text.lower():
                found.append(skill)
        return found

    def _extract_skills_combined(self, row) -> list[str]:
        """合并职责段与要求段提取技能并去重"""
        desc_skills = self._extract_skills(row.get("job_desc"))
        req_skills = self._extract_skills(row.get("job_requirements"))
        result = list(desc_skills)
        for s in req_skills:
            if s not in result:
                result.append(s)
        return result

    def _extract_skills_vectorized(self, df: pd.DataFrame) -> list[list[str]]:
        """向量化技能提取：合并职责段与要求段，用 str.contains 构造布尔矩阵"""
        desc = df["job_desc"].fillna("").astype(str)
        req = df["job_requirements"].fillna("").astype(str)
        combined = (desc + " " + req).str.lower()
        lowered = [s.lower() for s in SKILL_KEYWORDS]
        n = len(df)
        matrix = np.zeros((n, len(lowered)), dtype=bool)
        for i, keyword in enumerate(lowered):
            matrix[:, i] = combined.str.contains(keyword, regex=False).to_numpy()
        result = []
        for j in range(n):
            result.append([SKILL_KEYWORDS[i] for i in np.where(matrix[j])[0]])
        return result

    def run_and_export(self, items: list[dict], filename: str = "cleaned") -> dict:
        """清洗 + 导出 CSV / JSON，返回结果统计"""
        df = self.clean(items)
        csv_path = self.storage.save_clean_csv(f"{filename}.csv", df)
        json_path = self.storage.save_clean_json(f"{filename}.json", df.to_dict(orient="records"))
        return {
            "total": len(df),
            "csv": str(csv_path),
            "json": str(json_path),
        }


def extract_salary_min(text: str | None) -> float | None:
    """从薪资文本提取最低薪资数值（单位转换辅助，供后续分析用）"""
    if not text:
        return None
    match = re.search(r"(\d+(?:\.\d+)?)", str(text))
    if not match:
        return None
    return float(match.group(1))
