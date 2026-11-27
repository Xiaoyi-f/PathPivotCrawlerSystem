"""
MySQL 存储（可选）
清洗后的结构化 JD 落库到 captured_jd 表，供求职者端查询/分析使用
"""
import json
import math

from app.config import (
    MYSQL_DB,
    MYSQL_HOST,
    MYSQL_PASSWORD,
    MYSQL_PORT,
    MYSQL_TABLE,
    MYSQL_USER,
)
from app.utils.logger import get_logger

logger = get_logger("storage.mysql")

# captured_jd 表字段（与建表脚本 sql/captured_jd.sql 对齐）
_COLUMNS = [
    "source", "source_name", "source_url", "company_name", "job_title",
    "salary", "city", "experience", "education", "job_tags",
    "job_desc", "job_requirements", "skills", "published_at", "crawled_at",
]


class MySQLStorage:
    """封装 pymysql，未配置 MYSQL_PASSWORD 时自动降级为不可用"""

    def __init__(self, host=None, port=None, user=None, password=None, db=None, table=None):
        self.host = host or MYSQL_HOST
        self.port = port or MYSQL_PORT
        self.user = user or MYSQL_USER
        self.password = password if password is not None else MYSQL_PASSWORD
        self.db = db or MYSQL_DB
        self.table = table or MYSQL_TABLE
        self._conn = None

    @property
    def available(self) -> bool:
        return bool(self.password)

    def _connect(self):
        if self._conn is not None:
            return self._conn
        if not self.available:
            raise RuntimeError("未配置 MySQL 连接，MySQL 不可用")
        import pymysql

        self._conn = pymysql.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.db,
            charset="utf8mb4",
            connect_timeout=5,
            cursorclass=pymysql.cursors.DictCursor,
        )
        return self._conn

    def close(self):
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:  # noqa: BLE001
                pass
            self._conn = None

    def insert_many(self, items: list[dict]) -> dict:
        """
        批量插入结构化 JD，返回落库统计

        用 INSERT IGNORE 依赖 (source, source_url) 唯一键去重，重复运行清洗不产生脏数据。
        返回 {inserted: 本次新插入条数, skipped: 因唯一键冲突跳过的条数, total: 落库后表内总条数}
        MySQL 未配置时 total 为 -1
        """
        if not self.available:
            logger.warning("MySQL 未配置，跳过写入")
            return {"inserted": 0, "skipped": 0, "total": -1}
        if not items:
            return {"inserted": 0, "skipped": 0, "total": 0}
        conn = self._connect()
        placeholders = ", ".join(["%s"] * len(_COLUMNS))
        cols = ", ".join("`%s`" % c for c in _COLUMNS)
        sql = "INSERT IGNORE INTO `%s` (%s) VALUES (%s)" % (self.table, cols, placeholders)
        rows = [self._to_row(it) for it in items]
        try:
            with conn.cursor() as cursor:
                affected = cursor.executemany(sql, rows)
            conn.commit()
        except Exception as exc:  # noqa: BLE001
            logger.error("MySQL 写入失败: %s", exc)
            conn.rollback()
            return {"inserted": 0, "skipped": 0, "total": self.count()}
        inserted = int(affected)
        skipped = len(rows) - inserted
        total = self.count()
        logger.info("MySQL 落库：新增 %d 条，跳过 %d 条（已存在），表内共 %d 条", inserted, skipped, total)
        return {"inserted": inserted, "skipped": skipped, "total": total}

    @staticmethod
    def _to_row(item: dict) -> tuple:
        """把单条 JD 转成与 _COLUMNS 对齐的元组，list 字段转 JSON 字符串，NaN 转 None"""
        row = []
        for col in _COLUMNS:
            val = item.get(col)
            # pandas 清洗后可能残留 NaN，pymysql 不接受，统一转 None
            if isinstance(val, float) and math.isnan(val):
                val = None
            if col in ("job_tags", "skills") and isinstance(val, (list, dict)):
                val = json.dumps(val, ensure_ascii=False)
            row.append(val)
        return tuple(row)

    def count(self) -> int:
        """返回 captured_jd 表当前记录数，用于联调验证"""
        if not self.available:
            return -1
        conn = self._connect()
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS c FROM `%s`" % self.table)
            row = cursor.fetchone()
        return int(row["c"]) if row else 0

    def list_tables(self) -> list[dict]:
        """列出库中所有表及其元信息（name/comment/rowCount/columns），供前端表选择器"""
        if not self.available:
            return []
        conn = self._connect()
        result = []
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT TABLE_NAME, TABLE_COMMENT FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA=%s ORDER BY TABLE_NAME",
                (self.db,),
            )
            tables = cursor.fetchall()
            for t in tables:
                name = t["TABLE_NAME"]
                comment = t["TABLE_COMMENT"] or name
                cursor.execute("SELECT COUNT(*) AS c FROM `%s`" % name)
                row_count = int(cursor.fetchone()["c"])
                columns = self._columns(cursor, name)
                result.append({"name": name, "comment": comment, "rowCount": row_count, "columns": columns})
        return result

    def query_rows(self, table: str, keyword: str | None = None, source: str | None = None, page_num: int = 1, page_size: int = 10) -> dict:
        """
        分页查询表数据，返回 {list, total, columns}
        table 通过 information_schema 校验，天然防注入；job_tags/skills 转回 list 便于前端展示
        keyword 模糊匹配所有列，source 按数据源精确筛选
        """
        if not self.available:
            return {"list": [], "total": 0, "columns": []}
        conn = self._connect()
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
                (self.db, table),
            )
            if not cursor.fetchone():
                return {"list": [], "total": 0, "columns": []}
            columns = self._columns(cursor, table)

            where_parts: list[str] = []
            params: list = []
            if keyword:
                like_cols = " OR ".join("`%s` LIKE %%s" % c["name"] for c in columns)
                where_parts.append("(" + like_cols + ")")
                params += ["%" + keyword + "%"] * len(columns)
            if source:
                where_parts.append("`source` = %s")
                params.append(source)
            where = (" WHERE " + " AND ".join(where_parts)) if where_parts else ""

            cursor.execute("SELECT COUNT(*) AS c FROM `%s`%s" % (table, where), params)
            total = int(cursor.fetchone()["c"])

            offset = (max(page_num, 1) - 1) * max(page_size, 1)
            cursor.execute(
                "SELECT * FROM `%s`%s ORDER BY crawled_at DESC LIMIT %%s OFFSET %%s" % (table, where),
                params + [max(page_size, 1), offset],
            )
            rows = cursor.fetchall()
        return {"list": self._decode_rows(rows), "total": total, "columns": columns}

    def _columns(self, cursor, table: str) -> list[dict]:
        """查表列信息（name/type/comment）"""
        cursor.execute(
            "SELECT COLUMN_NAME, COLUMN_TYPE, COLUMN_COMMENT FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s ORDER BY ORDINAL_POSITION",
            (self.db, table),
        )
        return [
            {"name": c["COLUMN_NAME"], "type": c["COLUMN_TYPE"], "comment": c["COLUMN_COMMENT"] or ""}
            for c in cursor.fetchall()
        ]

    @staticmethod
    def _decode_rows(rows: list[dict]) -> list[dict]:
        """把 job_tags/skills 等 JSON 字符串列转回 list，datetime 转字符串，便于 JSON 序列化"""
        result = []
        for row in rows:
            item = {}
            for key, val in row.items():
                if key in ("job_tags", "skills") and isinstance(val, str):
                    try:
                        import json as _json

                        val = _json.loads(val)
                    except ValueError:
                        pass
                elif hasattr(val, "isoformat"):
                    val = val.isoformat()
                item[key] = val
            result.append(item)
        return result
