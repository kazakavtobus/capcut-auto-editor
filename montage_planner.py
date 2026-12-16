"""Variable-duration montage planning for locally owned/licensed footage."""
import random

def random_cut_ends(total, beats=(), rng=None):
    """Cover the track exactly, normally using 2–3 second shots."""
    rng = rng or random.SystemRandom()
    total = int(total)
    if total <= 0:
        raise ValueError('Некорректная длительность песни.')
    if total <= 3_000_000:
        return [total]
    low, high = 2_000_000, 3_000_000
    nmin = (total + high - 1) // high
    nmax = total // low
    if nmin > nmax:
        # A 3–4 second track cannot fit two shots of >=2 seconds.
        low = 1_500_000
        nmax = total // low
    # Avoid extreme shot counts when possible: at exact multiples these
    # force every shot to the same length and erase timing variation.
    candidates = list(range(nmin, nmax+1))
    flexible = [n for n in candidates if total-n*low >= 250_000 and n*high-total >= 250_000]
    n = rng.choice(flexible or candidates)
    beats = sorted({int(b) for b in beats if 0 < b < total})
    cuts, pos = [], 0
    for remaining in range(n - 1, 0, -1):
        a = max(pos + low, total - remaining * high)
        b = min(pos + high, total - remaining * low)
        target = rng.randint(a, b)
        nearby = [beat for beat in beats if a <= beat <= b and abs(beat-target) <= 120_000]
        if nearby:
            target = min(nearby, key=lambda beat: abs(beat-target))
        cuts.append(target)
        pos = target
    return cuts + [total]

def montage_order(rows, count, rng=None):
    """Use each selected clip once before reuse; prefer different source videos."""
    rng = rng or random.SystemRandom()
    if not rows or count < 1:
        raise ValueError('Нет доступных футажей.')
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Футажи в подборке должны быть уникальными.')
    if len(rows) < 2 and count > 1:
        raise ValueError('Для разнообразного монтажа нужны минимум два футажа.')
    result, available = [], list(range(len(rows)))
    while len(result) < count:
        if not available:
            available = list(range(len(rows)))
            rng.shuffle(available)
        if result:
            previous = result[-1]
            candidates = [i for i in available if i != previous and rows[i]['source'] != rows[previous]['source']]
            if not candidates:
                candidates = [i for i in available if i != previous]
        else:
            candidates = available
        chosen = candidates[0] if candidates else available[0]
        result.append(chosen)
        available.remove(chosen)
    return result

def montage_offsets(rows, order, bounds, rng=None):
    """Pick valid starts inside the actual stored clips, reserving rounding slack."""
    rng = rng or random.SystemRandom()
    offsets, previous = [], {}
    for idx, start, end in zip(order, [0]+bounds, bounds):
        maximum = max(0, min(4_850_000, int(rows[idx]['duration_us'])) - (end-start) - 100_000)
        choices = list(range(0, maximum+1, 100_000))
        different = [x for x in choices if x != previous.get(idx)]
        offset = rng.choice(different or choices)
        previous[idx] = offset
        offsets.append(offset)
    return offsets
