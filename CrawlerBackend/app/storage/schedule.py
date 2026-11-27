"""
定时抓取任务存储

用本地 JSON 文件持久化，不依赖数据库，保证服务重启后任务配置不丢失
"""
import json
import os
import threading
import uuid

from app.config import SCHEDULE_FILE
from app.utils.cron import cron_next
from app.utils.logger import get_logger
from app.utils.time import now_str

logger = get_logger("storage.schedule")


def build_default_schedules() -> list[dict]:
    """
    构建各数据源的默认定时任务

    覆盖 IT 全技术栈岗位关键词：后端语言、前端、数据算法、运维、测试安全、移动端、游戏、嵌入式、数据库
    免登录源（国聘/求职在线/猎聘/牛客）每天 1 次、条数 40，每源 12 个关键词覆盖细分方向
    需登录源（智联/前程无忧）每天 1 次、条数 25，每源 5 个核心关键词控制频率
    各源时间错峰、源内关键词按固定间隔错开，避免同时触发风控；BOSS 走 CDP 手动抓取，不参与定时
    配合各平台「最新发布」排序与 MySQL 去重，定时抓取可持续捕获新发布岗位
    """
    # 关键词到英文 slug 的映射，用于生成稳定唯一且可读的任务 id
    kw_slug = {
        # 后端语言
        "Java": "java",
        "Python": "python",
        "Golang": "golang",
        "C++": "cpp",
        "C#": "csharp",
        "Node.js": "nodejs",
        # 前端
        "前端开发": "frontend",
        "Vue": "vue",
        "React": "react",
        "TypeScript": "typescript",
        # 数据与算法
        "算法工程师": "algorithm",
        "大数据开发": "bigdata",
        "数据分析": "data-analysis",
        "机器学习": "ml",
        "深度学习": "deep-learning",
        # 运维与基础
        "运维工程师": "ops",
        "DevOps": "devops",
        "SRE": "sre",
        "DBA": "dba",
        "云原生": "cloud-native",
        "架构师": "architect",
        # 测试与安全
        "测试开发": "test-dev",
        "信息安全": "security",
        "网络安全": "net-security",
        # 移动与客户端
        "Android": "android",
        "iOS": "ios",
        "客户端开发": "client",
        # 游戏与多媒体
        "游戏开发": "game-dev",
        "音视频": "audio-video",
        # 其他
        "嵌入式": "embedded",
        "数据库": "database",
    }

    # (source_key, source_name, keywords, start_hour, start_minute, step_minutes, limit)
    plans = [
        ("guopin", "国聘", ["Java", "Python", "C++", "C#", "前端开发", "算法工程师", "大数据开发", "数据分析", "运维工程师", "信息安全", "网络安全", "嵌入式", "数据库"], 9, 0, 10, 40),
        ("public_job", "求职在线", ["Java", "Python", "Golang", "Node.js", "前端开发", "Vue", "React", "DevOps", "测试开发", "Android", "iOS", "客户端开发", "游戏开发"], 11, 10, 10, 40),
        ("liepin", "猎聘", ["Java", "Python", "Golang", "C++", "算法工程师", "机器学习", "深度学习", "运维工程师", "SRE", "DBA", "云原生", "架构师"], 13, 20, 10, 40),
        ("nowcoder", "牛客网", ["Java", "Python", "C++", "前端开发", "Vue", "React", "TypeScript", "算法工程师", "机器学习", "测试开发", "Android", "iOS", "音视频"], 15, 20, 10, 40),
        ("zhilian", "智联招聘", ["Java", "Python", "前端开发", "算法工程师", "测试开发"], 17, 40, 30, 25),
        ("job51", "前程无忧", ["Java", "Python", "前端开发", "数据分析", "运维工程师"], 17, 50, 30, 25),
    ]

    jobs = []
    for source_key, source_name, keywords, start_hour, start_minute, step_minutes, limit in plans:
        for idx, keyword in enumerate(keywords):
            total_min = start_hour * 60 + start_minute + idx * step_minutes
            hour = total_min // 60
            minute = total_min % 60
            cron_expr = "0 %d %d * * *" % (minute, hour)
            slug = kw_slug.get(keyword, "custom")
            try:
                next_dt = cron_next(cron_expr)
            except ValueError:
                next_dt = None
            jobs.append(
                {
                    "id": "sch_default_%s_%s" % (source_key, slug),
                    "name": "%s-%s" % (source_name, keyword),
                    "source_key": source_key,
                    "keyword": keyword,
                    "city": None,
                    "page": 1,
                    "limit": limit,
                    "cron_expr": cron_expr,
                    "enabled": True,
                    "next_run_at": next_dt.strftime("%Y-%m-%d %H:%M:%S") if next_dt else None,
                    "last_status": "pending",
                    "last_run_at": None,
                    "last_error": None,
                    "last_count": 0,
                    "created_at": now_str(),
                }
            )
    return jobs


# 写文件互斥锁，防止并发读-改-写竞态
_lock = threading.Lock()


class ScheduleStore:
    """
    定时抓取任务读写
    """

    def __init__(self, file_path=None, seed_defaults=True):
        self.file_path = file_path or SCHEDULE_FILE
        self.seed_defaults = seed_defaults
        parent = os.path.dirname(os.path.abspath(self.file_path))
        os.makedirs(parent, exist_ok=True)

    def _ensure_seed(self):
        """首次访问时若任务文件不存在或为空，自动写入各数据源默认定时任务"""
        if not self.seed_defaults:
            return
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r", encoding="utf-8") as handle:
                    data = json.load(handle)
                if isinstance(data, list) and data:
                    return
            except (OSError, ValueError):
                pass
        self._save(build_default_schedules())

    def _load(self):
        self._ensure_seed()
        try:
            with open(self.file_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            return []
        return data if isinstance(data, list) else []

    def _save(self, jobs):
        tmp_path = self.file_path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as handle:
            json.dump(jobs, handle, ensure_ascii=False, indent=2)
        os.replace(tmp_path, self.file_path)

    def list_all(self):
        """返回全部任务，按创建时间倒序"""
        with _lock:
            jobs = self._load()
        jobs.sort(key=lambda j: j.get("created_at", ""), reverse=True)
        return jobs

    def get(self, job_id):
        """按 id 查单个任务，不存在返回 None"""
        with _lock:
            for j in self._load():
                if j.get("id") == job_id:
                    return j
        return None

    def upsert(self, job):
        """新建或更新任务；有 id 则覆盖，否则生成 id 与创建时间"""
        with _lock:
            jobs = self._load()
            job_id = job.get("id")
            if job_id:
                for idx, j in enumerate(jobs):
                    if j.get("id") == job_id:
                        job["created_at"] = j.get("created_at") or now_str()
                        jobs[idx] = job
                        self._save(jobs)
                        return job
            job["id"] = "sch_" + uuid.uuid4().hex[:12]
            job["created_at"] = job.get("created_at") or now_str()
            jobs.append(job)
            self._save(jobs)
            return job

    def delete(self, job_id):
        """删除任务，返回是否删除成功"""
        with _lock:
            jobs = self._load()
            remain = [j for j in jobs if j.get("id") != job_id]
            if len(remain) == len(jobs):
                return False
            self._save(remain)
            return True

    def patch(self, job_id, **fields):
        """局部更新任务字段，返回更新后的任务"""
        with _lock:
            jobs = self._load()
            for j in jobs:
                if j.get("id") == job_id:
                    j.update(fields)
                    self._save(jobs)
                    return j
        return None
