from collections import deque


class RecentlyViewed:
    def __init__(self, size=5):
        self._cars = deque(maxlen=size)

    def add(self, car):
        if car in self._cars:
            self._cars.remove(car)
        self._cars.appendleft(car)

    @property
    def cars(self):
        return list(self._cars)
