CREATE TABLE `users` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '用户ID，主键',
  `username` VARCHAR(50) NOT NULL COMMENT '用户名，唯一',
  `nickname` VARCHAR(100) DEFAULT NULL COMMENT '昵称',
  `email` VARCHAR(100) NOT NULL COMMENT '邮箱地址，唯一',
  `password_hash` CHAR(60) NOT NULL COMMENT '密码哈希值（bcrypt）',
  `avatar_url` VARCHAR(500) DEFAULT NULL COMMENT '头像URL',
  `bio` TEXT COMMENT '个人简介',
  `hide_activity` TINYINT(1) DEFAULT 0 COMMENT '是否隐藏活动状态（1=隐藏，0=显示）',
  `is_active` TINYINT(1) DEFAULT 1 COMMENT '账户是否激活（1=激活，0=禁用）',
  `is_verified` TINYINT(1) DEFAULT 0 COMMENT '邮箱是否验证',
  `last_login_at` DATETIME DEFAULT NULL COMMENT '最后登录时间',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`),
  UNIQUE KEY `uk_email` (`email`),
  KEY `idx_created_at` (`created_at`),
  KEY `idx_login` (`username`, `is_active`),
  KEY `idx_verification` (`email`, `is_verified`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表';

CREATE TABLE `user_actions` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '行为记录ID，主键',
  `user_id` INT UNSIGNED NOT NULL COMMENT '用户ID',
  `action_type` ENUM(
    'update_book_status',      -- 更新阅读状态
    'write_review',           -- 写书评
    'create_book_list',       -- 创建书单
    'rate_book',              -- 评分书籍
    'tag_book',               -- 为书籍打标签
  ) NOT NULL COMMENT '行为类型',
  `target_type` ENUM('book', 'review', 'book_list', 'user', 'tag') NOT NULL COMMENT '目标类型',
  `target_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '目标ID（根据target_type确定）',
  `action_timestamp` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT '行为发生时间（精确到微秒）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  
  PRIMARY KEY (`id`),
  KEY `fk_user_actions_user` (`user_id`),
  KEY `idx_action_type` (`action_type`),
  KEY `idx_target` (`target_type`, `target_id`),
  KEY `idx_action_timestamp` (`action_timestamp`),
  KEY `idx_user_action_timestamp` (`user_id`, `action_timestamp`),
  CONSTRAINT `fk_user_actions_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户行为记录表';

CREATE TABLE `books` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '书籍ID，主键',
  `isbn` VARCHAR(20) DEFAULT NULL COMMENT 'ISBN号',
  `isbn13` VARCHAR(20) DEFAULT NULL COMMENT 'ISBN-13号',
  `title` VARCHAR(500) NOT NULL COMMENT '书名',
  `subtitle` VARCHAR(500) DEFAULT NULL COMMENT '副标题',
  `original_title` VARCHAR(500) DEFAULT NULL COMMENT '原书名',
  `publisher` VARCHAR(200) DEFAULT NULL COMMENT '出版社',
  `publish_date` DATE DEFAULT NULL COMMENT '出版日期',
  `cover_url` VARCHAR(500) DEFAULT NULL COMMENT '封面URL',
  `summary` TEXT COMMENT '内容简介',
  `catalog` TEXT COMMENT '目录',
  `rating_avg` DECIMAL(3,2) DEFAULT 0.00 COMMENT '平均评分',
  `rating_count` INT DEFAULT 0 COMMENT '评分人数',
  `review_count` INT DEFAULT 0 COMMENT '书评数量',
  `want_read_count` INT DEFAULT 0 COMMENT '想读人数',
  `reading_count` INT DEFAULT 0 COMMENT '在读人数',
  `read_count` INT DEFAULT 0 COMMENT '已读人数',
  `metadata_fetched_at` DATETIME DEFAULT NULL COMMENT '元数据获取时间',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_isbn` (`isbn`),
  UNIQUE KEY `uk_isbn13` (`isbn13`),
  KEY `idx_title` (`title`(100)),
  KEY `idx_publisher` (`publisher`),
  KEY `idx_rating_avg` (`rating_avg`),
  FULLTEXT KEY `ft_title_summary` (`title`, `summary`) WITH PARSER ngram
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='书籍表';

CREATE TABLE `contributors` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '贡献者ID，主键',
  `name` VARCHAR(200) NOT NULL COMMENT '贡献者姓名',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_name` (`name`),
  KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='书籍献者表（作者、译者）';

CREATE TABLE `book_contributors` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '关联ID，主键',
  `book_id` INT UNSIGNED NOT NULL COMMENT '书籍ID',
  `contributor_id` INT UNSIGNED NOT NULL COMMENT '贡献者ID',
  `role_type` ENUM('author', 'translator') DEFAULT 'author' COMMENT '角色类型',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_book_contributor_role` (`book_id`, `contributor_id`, `role_type`),
  KEY `fk_book_contributors_book` (`book_id`),
  KEY `fk_book_contributors_contributor` (`contributor_id`),
  KEY `idx_role_type` (`role_type`),
  CONSTRAINT `fk_book_contributors_book` FOREIGN KEY (`book_id`) REFERENCES `books` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_book_contributors_contributor` FOREIGN KEY (`contributor_id`) REFERENCES `contributors` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='书籍-贡献者关联表';

CREATE TABLE `tags` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '标签ID，主键',
  `name` VARCHAR(50) NOT NULL COMMENT '标签名称',
  `usage_count` INT DEFAULT 0 COMMENT '使用次数',
  `is_system` TINYINT(1) DEFAULT 0 COMMENT '是否为系统标签（1=是，0=否）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_name` (`name`),
  KEY `idx_usage_count` (`usage_count`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='标签表';

CREATE TABLE `user_book_relations` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '关系ID，主键',
  `user_id` INT UNSIGNED NOT NULL COMMENT '用户ID',
  `book_id` INT UNSIGNED NOT NULL COMMENT '书籍ID',
  `status` ENUM('want_to_read', 'reading', 'read') NOT NULL COMMENT '阅读状态',
  `rating` DECIMAL(3,1) UNSIGNED DEFAULT NULL COMMENT '用户评分（1.0-5.0，0.5为步长）',
  `start_date` DATE DEFAULT NULL COMMENT '开始阅读日期',
  `finish_date` DATE DEFAULT NULL COMMENT '结束阅读日期',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_book` (`user_id`, `book_id`),
  KEY `fk_user_book_relations_user` (`user_id`),
  KEY `fk_user_book_relations_book` (`book_id`),
  KEY `idx_user_status_updated` (`user_id`, `status`, `updated_at` DESC),
  KEY `idx_user_rating_updated` (`user_id`, `rating` DESC, `updated_at` DESC),
  CONSTRAINT `fk_user_book_relations_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_user_book_relations_book` FOREIGN KEY (`book_id`) REFERENCES `books` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户-书籍关系表（阅读状态）';

CREATE TABLE `reviews` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '书评ID，主键',
  `user_id` INT UNSIGNED NOT NULL COMMENT '用户ID',
  `book_id` INT UNSIGNED NOT NULL COMMENT '书籍ID',
  `title` VARCHAR(200) DEFAULT NULL COMMENT '书评标题',
  `content` TEXT NOT NULL COMMENT '书评内容',
  `is_spoiler` TINYINT(1) DEFAULT 0 COMMENT '是否包含剧透（1=是，0=否）',
  `is_public` TINYINT(1) DEFAULT 1 COMMENT '是否公开（1=是，0=否）',
  `like_count` INT UNSIGNED DEFAULT 0 COMMENT '点赞数',
  `comment_count` INT UNSIGNED DEFAULT 0 COMMENT '评论数',
  `word_count` INT UNSIGNED DEFAULT 0 COMMENT '字数统计',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_book_review` (`user_id`, `book_id`),
  KEY `fk_reviews_user` (`user_id`),
  KEY `fk_reviews_book` (`book_id`),
  KEY `idx_created_at` (`created_at`),
  KEY `idx_like_count` (`like_count`),
  FULLTEXT KEY `ft_content` (`content`) WITH PARSER ngram,
  CONSTRAINT `fk_reviews_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_reviews_book` FOREIGN KEY (`book_id`) REFERENCES `books` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='书评表';

CREATE TABLE `user_interest_vectors` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '记录ID，主键',
  `user_id` INT UNSIGNED NOT NULL COMMENT '用户ID',
  `tag_id` INT UNSIGNED NOT NULL COMMENT '标签ID',
  `weight` DECIMAL(10,6) NOT NULL COMMENT '兴趣权重（0-1之间）',
  `source_type` ENUM('explicit_rating', 'review_content', 'book_tags', 'manual_selection') NOT NULL COMMENT '权重来源类型',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_tag` (`user_id`, `tag_id`),
  KEY `fk_user_interest_vectors_user` (`user_id`),
  KEY `fk_user_interest_vectors_tag` (`tag_id`),
  KEY `idx_weight` (`weight`),
  KEY `idx_user_weight` (`user_id`, `weight` DESC),
  CONSTRAINT `fk_user_interest_vectors_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_user_interest_vectors_tag` FOREIGN KEY (`tag_id`) REFERENCES `tags` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户兴趣向量表（稀疏向量存储）';

CREATE TABLE `book_tags` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '关联ID，主键',
  `book_id` INT UNSIGNED NOT NULL COMMENT '书籍ID',
  `tag_id` INT UNSIGNED NOT NULL COMMENT '标签ID',
  `source` ENUM('api', 'user_generated', 'system') DEFAULT 'user_generated' COMMENT '标签来源',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_book_tag` (`book_id`, `tag_id`),
  KEY `fk_book_tags_book` (`book_id`),
  KEY `fk_book_tags_tag` (`tag_id`),
  CONSTRAINT `fk_book_tags_book` FOREIGN KEY (`book_id`) REFERENCES `books` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_book_tags_tag` FOREIGN KEY (`tag_id`) REFERENCES `tags` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='书籍-标签关联表';

CREATE TABLE `book_lists` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '书单ID，主键',
  `user_id` INT UNSIGNED NOT NULL COMMENT '创建者用户ID',
  `title` VARCHAR(200) NOT NULL COMMENT '书单标题',
  `description` TEXT COMMENT '书单描述',
  `cover_url` VARCHAR(500) DEFAULT NULL COMMENT '书单封面URL',
  `is_public` TINYINT(1) DEFAULT 1 COMMENT '是否公开（1=是，0=否）',
  `like_count` INT UNSIGNED DEFAULT 0 COMMENT '点赞数',
  `view_count` INT UNSIGNED DEFAULT 0 COMMENT '浏览数',
  `book_count` INT UNSIGNED DEFAULT 0 COMMENT '书籍数量',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  
  PRIMARY KEY (`id`),
  KEY `fk_book_lists_user` (`user_id`),
  KEY `idx_is_public` (`is_public`),
  KEY `idx_created_at` (`created_at`),
  KEY `idx_like_count` (`like_count`),
  KEY `idx_user_public_created` (`user_id`, `is_public`, `created_at` DESC),
  KEY `idx_public_popular` (`is_public`, `like_count` DESC, `created_at` DESC),
  FULLTEXT KEY `ft_title_description` (`title`, `description`) WITH PARSER ngram,
  CONSTRAINT `fk_book_lists_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='书单表';

CREATE TABLE `book_list_items` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '书单项ID，主键',
  `book_list_id` INT UNSIGNED NOT NULL COMMENT '书单ID',
  `book_id` INT UNSIGNED NOT NULL COMMENT '书籍ID',
  `position` INT DEFAULT 0 COMMENT '在书单中的位置（排序用）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_book_list_book` (`book_list_id`, `book_id`),
  KEY `fk_book_list_items_book_list` (`book_list_id`),
  KEY `fk_book_list_items_book` (`book_id`),
  KEY `idx_position` (`position`),
  CONSTRAINT `fk_book_list_items_book_list` FOREIGN KEY (`book_list_id`) REFERENCES `book_lists` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_book_list_items_book` FOREIGN KEY (`book_id`) REFERENCES `books` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='书单项表';

CREATE TABLE `user_follows` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '关注关系ID，主键',
  `follower_id` INT UNSIGNED NOT NULL COMMENT '关注者ID',
  `following_id` INT UNSIGNED NOT NULL COMMENT '被关注者ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '关注时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_follower_following` (`follower_id`, `following_id`),
  KEY `fk_user_follows_follower` (`follower_id`),
  KEY `fk_user_follows_following` (`following_id`),
  KEY `idx_created_at` (`created_at`),
  CONSTRAINT `fk_user_follows_follower` FOREIGN KEY (`follower_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_user_follows_following` FOREIGN KEY (`following_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户关注关系表';

CREATE TABLE `book_list_collections` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '收藏ID，主键',
  `user_id` INT UNSIGNED NOT NULL COMMENT '收藏用户ID',
  `book_list_id` INT UNSIGNED NOT NULL COMMENT '被收藏的书单ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '收藏时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_book_list` (`user_id`, `book_list_id`),
  KEY `fk_book_list_collections_user` (`user_id`),
  KEY `fk_book_list_collections_book_list` (`book_list_id`),
  KEY `idx_created_at` (`created_at`),
  CONSTRAINT `fk_book_list_collections_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_book_list_collections_book_list` FOREIGN KEY (`book_list_id`) REFERENCES `book_lists` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='书单收藏表';

CREATE TABLE `likes` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '点赞ID，主键',
  `user_id` INT UNSIGNED NOT NULL COMMENT '点赞用户ID',
  `target_type` ENUM('review', 'book_list', 'comment') NOT NULL COMMENT '点赞目标类型',
  `target_id` BIGINT UNSIGNED NOT NULL COMMENT '点赞目标ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '点赞时间',
  
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_target` (`user_id`, `target_type`, `target_id`),
  KEY `fk_likes_user` (`user_id`),
  KEY `idx_target` (`target_type`, `target_id`),
  KEY `idx_created_at` (`created_at`),
  CONSTRAINT `fk_likes_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='点赞表（支持书评、书单、评论等）';

CREATE TABLE `comments` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '评论ID，主键',
  `user_id` INT UNSIGNED NOT NULL COMMENT '评论用户ID',
  `review_id` BIGINT UNSIGNED NOT NULL COMMENT '书评ID',
  `parent_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '父评论ID（支持回复）',
  `content` TEXT NOT NULL COMMENT '评论内容',
  `like_count` INT UNSIGNED DEFAULT 0 COMMENT '点赞数',
  `is_deleted` TINYINT(1) DEFAULT 0 COMMENT '是否已删除（1=是，0=否）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  
  PRIMARY KEY (`id`),
  KEY `fk_comments_user` (`user_id`),
  KEY `fk_comments_review` (`review_id`),
  KEY `fk_comments_parent` (`parent_id`),
  KEY `idx_created_at` (`created_at`),
  KEY `idx_review_parent` (`review_id`, `parent_id`, `created_at`),
  CONSTRAINT `fk_comments_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_comments_review` FOREIGN KEY (`review_id`) REFERENCES `reviews` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_comments_parent` FOREIGN KEY (`parent_id`) REFERENCES `comments` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='评论表（用户对书评的评论）';

-- --------------------------------------------------
-- 密码重置表（用于忘记密码功能）
-- --------------------------------------------------
CREATE TABLE `password_resets` (
  `email` VARCHAR(100) NOT NULL COMMENT '用户邮箱',
  `token` CHAR(64) NOT NULL COMMENT '重置token',
  `expires_at` DATETIME NOT NULL COMMENT '过期时间',
  PRIMARY KEY (`email`),
  KEY `idx_token` (`token`),
  KEY `idx_expires_at` (`expires_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='密码重置表';


