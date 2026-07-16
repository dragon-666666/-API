-- ============================================================
-- 记账 App 数据库初始化脚本
-- 字符集: utf8mb4  排序规则: utf8mb4_unicode_ci
-- 引擎: InnoDB
-- ============================================================

-- 创建数据库（如尚不存在）
CREATE DATABASE IF NOT EXISTS finance_tracker
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;

USE finance_tracker;

-- ============================================================
-- 1. 用户表 (users)
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id              BIGINT UNSIGNED  NOT NULL AUTO_INCREMENT  COMMENT '用户ID',
    username        VARCHAR(50)      NOT NULL                 COMMENT '用户名',
    email           VARCHAR(100)     DEFAULT NULL             COMMENT '邮箱',
    phone           VARCHAR(20)      DEFAULT NULL             COMMENT '手机号',
    password_hash   VARCHAR(255)     NOT NULL                 COMMENT '密码哈希 (bcrypt/scrypt)',
    avatar_url      VARCHAR(500)     DEFAULT NULL             COMMENT '头像URL',
    is_active       TINYINT(1)       NOT NULL DEFAULT 1      COMMENT '账号状态: 1-启用 0-禁用',
    last_login_at   DATETIME         DEFAULT NULL             COMMENT '最后登录时间',
    created_at      DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at      DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    UNIQUE INDEX idx_username (username),
    UNIQUE INDEX idx_email (email),
    UNIQUE INDEX idx_phone (phone),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表';


-- ============================================================
-- 2. 交易记录表 (transactions)
-- ============================================================
CREATE TABLE IF NOT EXISTS transactions (
    id              BIGINT UNSIGNED  NOT NULL AUTO_INCREMENT  COMMENT '交易ID',
    user_id         BIGINT UNSIGNED  NOT NULL                 COMMENT '用户ID (外键)',
    type            ENUM('income','expense') NOT NULL         COMMENT '交易类型: income-收入 expense-支出',
    amount          DECIMAL(12,2)    NOT NULL                 COMMENT '金额 (精确到分)',
    category        VARCHAR(50)      NOT NULL                 COMMENT '分类名称 (如: 餐饮、交通、购物、娱乐、工资、理财等)',
    account_type    VARCHAR(30)      DEFAULT NULL             COMMENT '账户类型 (如: 现金、银行卡、微信、支付宝)',
    transaction_date DATE            NOT NULL                 COMMENT '交易日期',
    note            VARCHAR(200)     DEFAULT NULL             COMMENT '备注说明',
    created_at      DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at      DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    -- 外键：关联用户表，用户删除时级联删除其所有交易记录
    CONSTRAINT fk_transactions_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    -- 组合索引：用户 + 交易日期（最常用的查询场景）
    INDEX idx_user_date (user_id, transaction_date),
    -- 索引：按类型筛选
    INDEX idx_type (type),
    -- 索引：按分类筛选
    INDEX idx_category (category),
    -- 组合索引：用户 + 分类 + 日期（统计查询场景）
    INDEX idx_user_category_date (user_id, category, transaction_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='交易记录表';


-- ============================================================
-- 3. 预算表 (budgets)
-- ============================================================
CREATE TABLE IF NOT EXISTS budgets (
    id              BIGINT UNSIGNED  NOT NULL AUTO_INCREMENT  COMMENT '预算ID',
    user_id         BIGINT UNSIGNED  NOT NULL                 COMMENT '用户ID (外键)',
    year_month      CHAR(7)          NOT NULL                 COMMENT '预算月份 (格式: YYYY-MM)',
    total_budget    DECIMAL(12,2)    DEFAULT NULL             COMMENT '月度总预算',
    category_budgets JSON            DEFAULT NULL             COMMENT '分类预算 (JSON格式，例: {"餐饮":1500,"交通":500})',
    is_alerted      TINYINT(1)       NOT NULL DEFAULT 0      COMMENT '是否已触发预警: 1-已预警 0-未预警',
    created_at      DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at      DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (id),
    -- 外键：关联用户表
    CONSTRAINT fk_budgets_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    -- 唯一索引：同一用户每月只能有一条预算记录
    UNIQUE INDEX idx_user_month (user_id, year_month),
    INDEX idx_year_month (year_month)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='预算表';


-- ============================================================
-- 预设数据：默认交易分类
-- ============================================================
-- 支出分类
--   餐饮、交通、购物、娱乐、居住、通讯、医疗、教育、人情、日用、服饰、美容、运动、宠物、数码、其他
-- 收入分类
--   工资、奖金、理财、兼职、报销、红包、退款、其他


-- ============================================================
-- 示例：创建管理员账号（密码: admin123，生产环境务必修改）
-- ============================================================
-- INSERT INTO users (username, email, password_hash) VALUES
-- ('admin', 'admin@example.com', '$2b$12$...');  -- 使用 bcrypt 哈希
