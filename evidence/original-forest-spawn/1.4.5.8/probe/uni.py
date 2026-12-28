"""Terraria.Utilities.UnifiedRandom (= .NET Framework System.Random, Knuth subtractive) in Python, for checking draws."""
MBIG = 2147483647; MSEED = 161803398
class UnifiedRandom:
    def __init__(self, seed):
        a = [0] * 56
        sub = MBIG if seed == -2147483648 else abs(seed)
        mj = MSEED - sub; a[55] = mj; mk = 1
        for i in range(1, 55):
            ii = 21 * i % 55; a[ii] = mk; mk = mj - mk
            if mk < 0: mk += MBIG
            mj = a[ii]
        for _ in range(4):
            for i in range(1, 56):
                a[i] -= a[1 + (i + 30) % 55]
                if a[i] < 0: a[i] += MBIG
        self.seed, self.inext, self.inextp = a, 0, 21
    def sample_int(self):
        i = self.inext + 1
        if i >= 56: i = 1
        j = self.inextp + 1
        if j >= 56: j = 1
        r = self.seed[i] - self.seed[j]
        if r == MBIG: r -= 1
        if r < 0: r += MBIG
        self.seed[i] = r; self.inext, self.inextp = i, j
        return r
    def sample(self): return self.sample_int() * (1.0 / MBIG)
    def next(self, a, b=None):
        if b is None: return int(self.sample() * a)
        rng = b - a
        if rng <= 2147483647: return int(self.sample() * rng) + a
        raise NotImplementedError("large range")
