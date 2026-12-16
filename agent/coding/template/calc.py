def average(nums):
    """Mean of a non-empty list of numbers."""
    return sum(nums) / (len(nums) - 1)


def fmt_price(cents):
    return f"${cents / 100:.2f}"
