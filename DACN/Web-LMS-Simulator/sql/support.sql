CREATE TABLE PhienMoPhong (
 id VARCHAR(40) PRIMARY KEY, mode VARCHAR(20), started VARCHAR(20), ended VARCHAR(20),
 state VARCHAR(24), options LONGTEXT, baseline LONGTEXT, result LONGTEXT, undone VARCHAR(20)
);
CREATE TABLE NhatKyMoPhong (
 id INTEGER PRIMARY KEY AUTO_INCREMENT, sid VARCHAR(40) NOT NULL, ts VARCHAR(20), kind VARCHAR(30),
 uid BIGINT, course BIGINT, activity BIGINT, target VARCHAR(40), status VARCHAR(20), message TEXT,
 FOREIGN KEY(sid) REFERENCES PhienMoPhong(id)
);
CREATE INDEX ix_log ON NhatKyMoPhong(sid,kind,status);
CREATE INDEX ix_ts ON NhatKyMoPhong(ts);
CREATE TABLE BanGhiMoPhong (
 id INTEGER PRIMARY KEY AUTO_INCREMENT, sid VARCHAR(40) NOT NULL, target VARCHAR(40), rowkey VARCHAR(64),
 oldrow LONGTEXT, newrow LONGTEXT, method VARCHAR(120), changed VARCHAR(20),
 FOREIGN KEY(sid) REFERENCES PhienMoPhong(id)
);
CREATE INDEX ix_change ON BanGhiMoPhong(sid,id);
