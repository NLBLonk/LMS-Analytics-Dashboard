import math

import config as c

DEFAULTS = dict(
    interval=10,
    minimum=1,
    maximum=5,
    total=100,
    duration=0,
    weights=[10, 40, 30, 20],
    deadlineDays=7,
    seed=42,
    courses=[],
    students=[],
)


def number(x, lo=1, hi=2**53 - 1, integer=True):
    try:
        n = float(x)
    except (TypeError, ValueError, OverflowError):
        n = None
    if (
        isinstance(x, bool)
        or n is None
        or not math.isfinite(n)
        or not lo <= n <= hi
        or (integer and not n.is_integer())
    ):
        raise ValueError(f"Giá trị phải nằm trong khoảng {lo} đến {hi}.")
    return int(n) if integer else n


def options(data):
    v = {k: data.get(k, d) for k, d in DEFAULTS.items()}
    for key, lo, hi in [
        ("interval", 1, 3600),
        ("minimum", 1, 100),
        ("maximum", 1, 100),
        ("total", 1, 5000),
        ("deadlineDays", 1, 365),
        ("duration", 0, 86400),
        ("seed", 0, 2**32 - 1),
    ]:
        v[key] = number(v[key], lo, hi)
    if v["minimum"] > v["maximum"]:
        raise ValueError("Số tối thiểu vượt số tối đa.")
    for key in ("students", "courses", "weights"):
        if not isinstance(v[key], list) or len(v[key]) > 500:
            raise ValueError("Danh sách không hợp lệ.")
        v[key] = [number(i, 0 if key == "weights" else 1) for i in v[key]]
    # Accept older event forms only if all five creation weights are zero.
    if v["weights"][len(c.KINDS):] == [0] * 5:
        v["weights"] = v["weights"][:len(c.KINDS)]
    if len(v["weights"]) > len(c.KINDS):
        raise ValueError("Hãy dùng trang Tạo dữ liệu mới để thêm người, lớp, Quiz hoặc bài tập.")
    if len(v["weights"]) != len(c.KINDS) or not 1 <= sum(v["weights"]) <= 100:
        raise ValueError("Tổng tỷ lệ của 4 nghiệp vụ phải từ 1% đến 100%.")
    return v
