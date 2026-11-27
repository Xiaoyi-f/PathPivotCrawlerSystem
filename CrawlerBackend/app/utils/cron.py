"""
6 位 cron 表达式解析与下次执行时间计算

调度粒度到分钟，秒字段忽略（按 0 处理）
字段顺序：秒 分 时 日 月 周（5 位则省略秒）
支持：* 通配、单值、范围 a-b、列表 a,b,c
"""
from datetime import datetime, timedelta

# 周字段 0 与 7 均表示周日，1=周一 ... 6=周六
_WEEK_MAX = 7


def _parse_field(raw, lo, hi):
    """
    解析单个字段为整数集合

    支持 *、单值、范围 a-b、列表 a,b,c；非法或越界值抛 ValueError
    """
    values = set()
    for part in raw.split(","):
        part = part.strip()
        if not part:
            raise ValueError("cron 字段含空值")
        if part == "*":
            values.update(range(lo, hi + 1))
            continue
        if "-" in part:
            try:
                a, b = part.split("-", 1)
                a, b = int(a), int(b)
            except ValueError:
                raise ValueError("cron 范围非法: %s" % part)
            if a > b or a < lo or b > hi:
                raise ValueError("cron 范围越界: %s" % part)
            values.update(range(a, b + 1))
        else:
            try:
                v = int(part)
            except ValueError:
                raise ValueError("cron 值非法: %s" % part)
            if v < lo or v > hi:
                raise ValueError("cron 值越界: %s" % part)
            values.add(v)
    return values


def parse_cron(expr):
    """
    解析 5 位或 6 位 cron 表达式

    返回 dict：minute / hour / day / month / week（week 已转成 Python weekday，
    0=周一 ... 6=周日）
    """
    expr = (expr or "").strip()
    if not expr:
        raise ValueError("cron 表达式为空")
    parts = expr.split()
    if len(parts) == 6:
        parts = parts[1:]  # 丢弃秒字段
    if len(parts) != 5:
        raise ValueError("cron 需为 5 位或 6 位（分 时 日 月 周）")

    minute, hour, day, month, week = parts
    parsed = {
        "minute": _parse_field(minute, 0, 59),
        "hour": _parse_field(hour, 0, 23),
        "day": _parse_field(day, 1, 31),
        "month": _parse_field(month, 1, 12),
    }

    # 周字段：cron 的 0/7=周日、1=周一...6=周六，转 Python weekday（0=周一...6=周日）
    week_raw = _parse_field(week, 0, _WEEK_MAX)
    weekdays = set()
    for w in week_raw:
        weekdays.add(6 if w in (0, 7) else w - 1)
    parsed["week"] = weekdays
    return parsed


def _matches(fields, dt):
    """判断给定时间是否命中 cron 各字段"""
    return (
        dt.minute in fields["minute"]
        and dt.hour in fields["hour"]
        and dt.day in fields["day"]
        and dt.month in fields["month"]
        and dt.weekday() in fields["week"]
    )


def cron_next(expr, from_dt=None):
    """
    计算下一次命中时间（不含 from_dt 本身）

    从 from_dt 的下一分钟起逐分钟扫描，最多前瞻 2 年；找不到返回 None
    """
    fields = parse_cron(expr)
    from_dt = from_dt or datetime.now()
    dt = from_dt.replace(second=0, microsecond=0) + timedelta(minutes=1)
    limit = dt + timedelta(days=366 * 2)
    while dt <= limit:
        if _matches(fields, dt):
            return dt
        dt += timedelta(minutes=1)
    return None
