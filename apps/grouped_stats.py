import math
from dataclasses import dataclass

@dataclass
class ClassInterval:
    lower: float
    upper: float
    freq: int

    @property
    def midpoint(self) -> float:
        return (self.lower + self.upper) / 2.0

    @property
    def width(self) -> float:
        return self.upper - self.lower

class GroupedStatisticsEngine:
    """Calculates descriptive statistics for grouped frequency distributions in O(k)."""

    def __init__(self, intervals: list[ClassInterval]):
        if not intervals:
            raise ValueError("Intervals list cannot be empty.")
        self.intervals = intervals
        self.n = sum(item.freq for item in intervals)
        if self.n == 0:
            raise ValueError("Total frequency N must be greater than zero.")

    def mean(self) -> float:
        return sum(item.midpoint * item.freq for item in self.intervals) / self.n

    def variance(self) -> float:
        mu = self.mean()
        return sum(item.freq * ((item.midpoint - mu) ** 2) for item in self.intervals) / self.n

    def std_dev(self) -> float:
        return math.sqrt(self.variance())

    def quartile(self, q: int) -> float:
        if q not in (1, 2, 3):
            raise ValueError("Quartile index q must be 1, 2, or 3.")
        target = (q * self.n) / 4.0
        cum_freq = 0
        for item in self.intervals:
            prev_cf = cum_freq
            cum_freq += item.freq
            if cum_freq >= target:
                return item.lower + ((target - prev_cf) / item.freq) * item.width
        return self.intervals[-1].upper

    def mode(self) -> float:
        max_idx = max(range(len(self.intervals)), key=lambda i: self.intervals[i].freq)
        modal_class = self.intervals[max_idx]
        n_m = modal_class.freq
        n_prev = self.intervals[max_idx - 1].freq if max_idx > 0 else 0
        n_next = self.intervals[max_idx + 1].freq if max_idx < len(self.intervals) - 1 else 0

        denom = (n_m - n_prev) + (n_m - n_next)
        if denom == 0:
            return modal_class.midpoint
        return modal_class.lower + ((n_m - n_prev) / denom) * modal_class.width

if __name__ == "__main__":
    sample_data = [
        ClassInterval(10, 20, 5),
        ClassInterval(20, 30, 12),
        ClassInterval(30, 40, 15),
        ClassInterval(40, 50, 8),
    ]
    engine = GroupedStatisticsEngine(sample_data)
    print(f"N = {engine.n}")
    print(f"Mean = {engine.mean():.4f}")
    print(f"Mode = {engine.mode():.4f}")
    print(f"Q1 = {engine.quartile(1):.4f}, Q2 = {engine.quartile(2):.4f}, Q3 = {engine.quartile(3):.4f}")
    print(f"Variance = {engine.variance():.4f}, StdDev = {engine.std_dev():.4f}")
