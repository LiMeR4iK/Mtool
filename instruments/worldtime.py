from datetime import datetime, timezone, timedelta

NAME = "time"
HOTKEY = None
DESCRIPTION = "World clock & Unix timestamp converter (time [timestamp | yyyy-mm-dd])"

ZONES = [
    ("Kyiv (EET)", 2),
    ("UTC", 0),
    ("London", 0),
    ("New York (EST)", -5),
    ("Tokyo (JST)", 9),
]


def run(args):
    if not args:
        now_utc = datetime.now(timezone.utc)
        iso_year, iso_week, _ = now_utc.isocalendar()
        print(f"Unix Timestamp : {int(now_utc.timestamp())}")
        print(f"ISO Week       : {iso_year}-W{iso_week:02d}\n")
        for label, offset in ZONES:
            local_dt = now_utc.astimezone(timezone(timedelta(hours=offset)))
            print(f"  {label:<16} {local_dt.strftime('%Y-%m-%d  %H:%M:%S')}")
        return

    raw = " ".join(args).strip()

    # Timestamp -> Date
    try:
        ts = float(raw)
        if ts > 1e11:  # If provided in milliseconds
            ts /= 1000.0
        dt_utc = datetime.fromtimestamp(ts, tz=timezone.utc)
        dt_loc = dt_utc.astimezone()
        print(f"UTC   : {dt_utc.strftime('%Y-%m-%d %H:%M:%S UTC')}")
        print(f"Local : {dt_loc.strftime('%Y-%m-%d %H:%M:%S %Z')}")
        return
    except ValueError:
        pass

    # Date -> Timestamp
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(raw, fmt).replace(tzinfo=timezone.utc)
            print(f"Unix Timestamp (UTC): {int(dt.timestamp())}")
            return
        except ValueError:
            continue

    print("Usage: time | time <unix_ts> | time <YYYY-MM-DD [HH:MM]>")