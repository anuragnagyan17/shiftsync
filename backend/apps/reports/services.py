from datetime import timedelta


DAY = timedelta(days=1)


def distribute(days, start, end, monday):
    left = max(start, monday)
    stop = min(end, monday + 7 * DAY)
    while left < stop:
        index = (left - monday).days
        right = min(stop, monday + (index + 1) * DAY)
        days[index] += int((right - left).total_seconds())
        left = right
