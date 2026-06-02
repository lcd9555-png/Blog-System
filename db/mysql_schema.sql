CREATE TABLE user (
  id INT PRIMARY KEY AUTO_INCREMENT,
  username VARCHAR(20) NOT NULL UNIQUE,
  password VARCHAR(255) NOT NULL,
  role INT NOT NULL DEFAULT 0,
  status INT NOT NULL DEFAULT 0,
  login_fail_count INT DEFAULT 0,
  lock_until DATETIME NULL,
  create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE category (
  id INT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(10) NOT NULL UNIQUE,
  create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE article (
  id INT PRIMARY KEY AUTO_INCREMENT,
  title VARCHAR(50) NOT NULL,
  content TEXT NOT NULL,
  category_id INT NOT NULL,
  user_id INT NOT NULL,
  create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  update_time DATETIME NULL,
  CONSTRAINT fk_article_category FOREIGN KEY (category_id) REFERENCES category(id),
  CONSTRAINT fk_article_user FOREIGN KEY (user_id) REFERENCES user(id),
  INDEX idx_article_create_time (create_time),
  INDEX idx_article_category_id (category_id),
  INDEX idx_article_user_id (user_id),
  INDEX idx_article_title (title)
);

CREATE TABLE comment (
  id INT PRIMARY KEY AUTO_INCREMENT,
  content VARCHAR(500) NOT NULL,
  article_id INT NOT NULL,
  user_id INT NOT NULL,
  create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_comment_article FOREIGN KEY (article_id) REFERENCES article(id),
  CONSTRAINT fk_comment_user FOREIGN KEY (user_id) REFERENCES user(id),
  INDEX idx_comment_article_id (article_id),
  INDEX idx_comment_create_time (create_time),
  INDEX idx_comment_user_id (user_id)
);

CREATE TABLE refresh_token (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  token_id VARCHAR(36) NOT NULL UNIQUE,
  user_id INT NOT NULL,
  expires_at DATETIME NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  revoked TINYINT NOT NULL DEFAULT 0,
  CONSTRAINT fk_refresh_token_user FOREIGN KEY (user_id) REFERENCES user(id),
  INDEX idx_refresh_token_user_id (user_id)
);

CREATE TABLE audit_log (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  event_type VARCHAR(50) NOT NULL,
  actor_id INT NULL,
  target_type VARCHAR(50) NULL,
  target_id INT NULL,
  result VARCHAR(20) NOT NULL,
  ip VARCHAR(45) NULL,
  trace_id VARCHAR(36) NULL,
  details TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_audit_log_event_type (event_type),
  INDEX idx_audit_log_actor_id (actor_id),
  INDEX idx_audit_log_created_at (created_at)
);
