SET NAMES utf8mb4;
USE `maindb`;

-- ---------------------------------------------------------------------
-- 1. 数据源管理
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `data_source` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT   COMMENT '数据源ID',
  `name`            VARCHAR(128)    NOT NULL                  COMMENT '数据源名称',
  `source_type`     VARCHAR(32)     NOT NULL                  COMMENT '站点/API/平台类型',
  `base_url`        VARCHAR(512)    DEFAULT NULL              COMMENT '根URL',
  `config`          JSON            DEFAULT NULL              COMMENT '抓取配置',
  `status`          VARCHAR(16)     NOT NULL DEFAULT 'ACTIVE' COMMENT 'ACTIVE/PAUSED/DISABLED',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  PRIMARY KEY       (`id`),
  KEY `idx_status`  (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='爬虫数据源';

-- ---------------------------------------------------------------------
-- 2. 爬虫任务
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `crawler_task` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT    COMMENT '任务ID',
  `source_id`       BIGINT UNSIGNED NOT NULL                   COMMENT '关联 data_source.id',
  `task_name`       VARCHAR(128)    NOT NULL                   COMMENT '任务名称',
  `target_url`      VARCHAR(512)    DEFAULT NULL               COMMENT '目标URL/规则', -- TODO 
  `status`          VARCHAR(16)     NOT NULL DEFAULT 'PENDING' COMMENT 'PENDING/RUNNING/SUCCESS/FAILED',
  `schedule_id`     BIGINT UNSIGNED DEFAULT NULL               COMMENT '关联 schedule_job.id',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  PRIMARY KEY       (`id`),
  KEY `idx_source`  (`source_id`),
  KEY `idx_status`  (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='爬虫任务';

-- ---------------------------------------------------------------------
-- 3. 定时调度
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `schedule_job` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT   COMMENT '调度ID',
  `job_name`        VARCHAR(128)    NOT NULL                  COMMENT '调度名',
  `cron`            VARCHAR(64)     NOT NULL                  COMMENT 'Cron表达式',
  `task_id`         BIGINT UNSIGNED DEFAULT NULL              COMMENT '关联 crawler_task.id',
  `status`          VARCHAR(16)     NOT NULL DEFAULT 'ACTIVE' COMMENT 'ACTIVE/PAUSED',
  `last_run_at`     DATETIME        DEFAULT NULL              COMMENT '上次执行时间',
  `next_run_at`     DATETIME        DEFAULT NULL              COMMENT '下次执行时间',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  PRIMARY KEY       (`id`),
  KEY `idx_status`  (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='定时调度';

-- ---------------------------------------------------------------------
-- 4. 字段字典
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `field_dict` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '字典ID',
  `field_name`      VARCHAR(64)     NOT NULL                COMMENT '字段名',
  `field_type`      VARCHAR(32)     DEFAULT NULL            COMMENT '字段类型',
  `source_field`    VARCHAR(128)    DEFAULT NULL            COMMENT '源字段映射',
  `description`     VARCHAR(255)    DEFAULT NULL            COMMENT '说明',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

  PRIMARY KEY           (`id`),
  UNIQUE KEY `uk_field` (`field_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='字段字典';

-- ---------------------------------------------------------------------
-- 5. 标准词表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `standard_term` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '词ID',
  `term`            VARCHAR(128)    NOT NULL                COMMENT '标准词',
  `aliases`         JSON            DEFAULT NULL            COMMENT '别名/同义词',
  `category`        VARCHAR(64)     DEFAULT NULL            COMMENT '词类（技能/岗位/学历等）',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

  PRIMARY KEY          (`id`),
  UNIQUE KEY `uk_term` (`term`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='标准词表';

-- ---------------------------------------------------------------------
-- 6. 清洗流水线
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `cleaning_pipeline` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT   COMMENT '流水线ID',
  `name`            VARCHAR(128)    NOT NULL                  COMMENT '流水线名',
  `steps`           JSON            DEFAULT NULL              COMMENT '清洗步骤（去重/标准化/映射/入库）',
  `source_id`       BIGINT UNSIGNED DEFAULT NULL              COMMENT '关联 data_source.id',
  `status`          VARCHAR(16)     NOT NULL DEFAULT 'ACTIVE' COMMENT 'ACTIVE/PAUSED',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='数据清洗流水线';

-- ---------------------------------------------------------------------
-- 7. Worker 节点监控
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `worker_node` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT   COMMENT '节点ID',
  `node_name`       VARCHAR(128)    NOT NULL                  COMMENT '节点名',
  `ip`              VARCHAR(45)     DEFAULT NULL              COMMENT '节点IP',
  `status`          VARCHAR(16)     NOT NULL DEFAULT 'ONLINE' COMMENT 'ONLINE/OFFLINE',
  `current_task`    BIGINT UNSIGNED DEFAULT NULL              COMMENT '当前任务ID',
  `heartbeat_at`    DATETIME        DEFAULT NULL              COMMENT '心跳时间',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

  PRIMARY KEY       (`id`),
  KEY `idx_status`  (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Worker节点';

-- ---------------------------------------------------------------------
-- 8. 爬虫运行日志
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `crawler_log` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '日志ID',
  `task_id`         BIGINT UNSIGNED DEFAULT NULL            COMMENT '关联 crawler_task.id',
  `level`           VARCHAR(8)      NOT NULL DEFAULT 'INFO' COMMENT 'INFO/WARN/ERROR',
  `message`         TEXT            DEFAULT NULL            COMMENT '日志内容',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

  PRIMARY KEY       (`id`),
  KEY `idx_task`    (`task_id`),
  KEY `idx_created` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='爬虫运行日志';

-- ---------------------------------------------------------------------
-- 9. 算法健康度（Analysis）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `algo_health` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '指标ID',
  `algo_name`       VARCHAR(128)    NOT NULL                COMMENT '算法名（抽取/匹配/趋势等）',
  `metric`          VARCHAR(64)     NOT NULL                COMMENT '指标（准确率/召回/F1等）',
  `metric_value`    DECIMAL(8,4)    DEFAULT NULL            COMMENT '指标值',
  `checked_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '统计时间',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

  PRIMARY KEY       (`id`),
  KEY `idx_algo`    (`algo_name`, `checked_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='算法健康度';

-- ---------------------------------------------------------------------
-- 10. 人工复核工作台（Analysis）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `manual_review` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT    COMMENT '复核ID',
  `review_type`     VARCHAR(32)     NOT NULL                   COMMENT '复核类型（抽取结果/图谱关系/趋势）',
  `source_id`       BIGINT UNSIGNED DEFAULT NULL               COMMENT '待复核数据ID',
  `content`         TEXT            DEFAULT NULL               COMMENT '待复核内容',
  `reviewer_id`     BIGINT UNSIGNED DEFAULT NULL               COMMENT '复核人',
  `result`          VARCHAR(16)     NOT NULL DEFAULT 'PENDING' COMMENT 'PENDING/PASS/REJECT',
  `comment`         TEXT            DEFAULT NULL               COMMENT '复核意见',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  PRIMARY KEY       (`id`),
  KEY `idx_type`    (`review_type`, `result`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='人工复核工作台';

-- ---------------------------------------------------------------------
-- 11. 方向趋势分析（Analysis）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `trend_analysis` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '趋势ID',
  `direction`       VARCHAR(128)    NOT NULL                COMMENT '方向（岗位/技能）',
  `trend`           VARCHAR(16)     NOT NULL                COMMENT 'rising/declining/stable',
  `data`            JSON            DEFAULT NULL            COMMENT '趋势数据',
  `period`          VARCHAR(16)     DEFAULT NULL            COMMENT '统计周期',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

  PRIMARY KEY         (`id`),
  KEY `idx_direction` (`direction`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='方向趋势分析';

-- ---------------------------------------------------------------------
-- 12. 证据链详情（Analysis，图谱大屏/诊断证据）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `evidence_detail` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '证据ID',
  `source_type`     VARCHAR(16)     NOT NULL                COMMENT 'resume/jd/graph',
  `source_id`       BIGINT UNSIGNED DEFAULT NULL            COMMENT '来源数据ID',
  `relation`        JSON            DEFAULT NULL            COMMENT '图谱关系/证据路径',
  `content`         TEXT            DEFAULT NULL            COMMENT '证据内容',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

  PRIMARY KEY       (`id`),
  KEY `idx_source`  (`source_type`, `source_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='证据链详情';
