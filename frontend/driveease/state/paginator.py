import math


class Paginator:
    def __init__(self, page_size=6):
        self.page_size = page_size
        self.current = 1

    def total_pages(self, count):
        return max(1, math.ceil(count / self.page_size))

    def slice(self, items):
        self.current = min(max(1, self.current), self.total_pages(len(items)))
        start = (self.current - 1) * self.page_size
        return items[start:start + self.page_size]
