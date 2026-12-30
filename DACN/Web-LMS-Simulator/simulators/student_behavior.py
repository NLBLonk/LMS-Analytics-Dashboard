# Trọng số tham gia, xác suất trễ, điểm trung bình giả định (thang 10).
PROFILES = [
    (1, 0.08, 7.5),
    (0.75, 0.18, 6.5),
    (0.28, 0.3, 5.4),
    (0.65, 0.86, 6),
    (0.9, 0.06, 8.8),
    (0.4, 0.46, 3.8),
]

# Lượt nộp bài tự động: tỉ lệ nộp trễ hạn và tỉ lệ nộp lại bài đã nộp.
LATE_RATE = 0.2
RESUBMIT_RATE = 0.15


def profile(uid, seed):
    return PROFILES[(uid + seed) % len(PROFILES)]


def random_score(rng, group, lo, hi):
    return round(lo + (hi - lo) * min(10, max(0, rng.gauss(group[2], 1.15))) / 10, 2)
