CREATE TABLE IF NOT EXISTS favorite (
  user_id INTEGER NOT NULL,
  post_id INTEGER NOT NULL,
  PRIMARY KEY (user_id, post_id), -- 3 号用户收藏了 6 号文章，表里就存一行 (3, 6)
  FOREIGN KEY (user_id) REFERENCES user (id),
  FOREIGN KEY (post_id) REFERENCES post (id)
);
