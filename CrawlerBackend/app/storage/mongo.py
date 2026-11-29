"""MongoDB 存储（可选）：原始 JD 先落 Mongo，再进入清洗流水线"""
from app.config import MONGO_COLLECTION, MONGO_DB, MONGO_URI
from app.utils.logger import get_logger

logger = get_logger("storage.mongo")


class MongoStorage:
    """封装 pymongo，未配置 MONGO_URI 时自动降级为不可用"""

    def __init__(self, uri: str | None = None, db: str | None = None, collection: str | None = None):
        # uri 传 None 用全局 MONGO_URI；传空字符串表示显式禁用（测试/降级场景）
        self.uri = MONGO_URI if uri is None else uri
        self.db_name = db or MONGO_DB
        self.collection_name = collection or MONGO_COLLECTION
        self._client = None

    @property
    def available(self) -> bool:
        return bool(self.uri)

    def _connect(self):
        if self._client is not None:
            return self._client
        if not self.uri:
            raise RuntimeError("未配置 MONGO_URI，MongoDB 不可用")
        # 延迟导入，避免未安装 pymongo 时 import 报错
        from pymongo import MongoClient

        self._client = MongoClient(self.uri, serverSelectionTimeoutMS=3000)
        return self._client

    def insert_many(self, items: list[dict]) -> int:
        """批量插入原始 JD，返回插入条数；MongoDB 不可用或写入失败时降级跳过，不影响主流程"""
        if not self.available:
            logger.debug("MongoDB 未配置，跳过写入")
            return 0
        if not items:
            return 0
        try:
            client = self._connect()
            coll = client[self.db_name][self.collection_name]
            # 拷贝后再插入：pymongo 会给每个 dict 就地写入 _id，避免污染调用方原始数据
            docs = [dict(it) for it in items]
            result = coll.insert_many(docs)
            logger.info("MongoDB 写入 %d 条", len(result.inserted_ids))
            return len(result.inserted_ids)
        except Exception as exc:  # noqa: BLE001
            # MongoDB 为可选存储，连接失败/写入失败均降级为本地 JSON，不让异常冒泡拖垮抓取
            logger.warning("MongoDB 写入失败，降级跳过: %s", exc)
            return 0

    def find(self, query: dict, limit: int = 100) -> list[dict]:
        if not self.available:
            return []
        try:
            client = self._connect()
            coll = client[self.db_name][self.collection_name]
            docs = coll.find(query).limit(limit)
            return [self._strip_id(doc) for doc in docs]
        except Exception as exc:  # noqa: BLE001
            logger.warning("MongoDB 查询失败，返回空: %s", exc)
            return []

    def find_all(self, source_key: str | None = None) -> list[dict]:
        """读取全部原始 JD（可按数据源过滤），作为清洗权威数据源；不可用返回空列表"""
        if not self.available:
            return []
        query = {"source": source_key} if source_key else {}
        try:
            client = self._connect()
            coll = client[self.db_name][self.collection_name]
            docs = coll.find(query)
            return [self._strip_id(doc) for doc in docs]
        except Exception as exc:  # noqa: BLE001
            logger.warning("MongoDB 查询失败，返回空: %s", exc)
            return []

    @staticmethod
    def _strip_id(doc: dict) -> dict:
        """去掉 Mongo 自带的 _id，方便转 JSON"""
        doc.pop("_id", None)
        return doc
