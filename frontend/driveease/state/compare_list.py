class CompareList:
    MAX = 3

    def __init__(self):
        self._cars = []

    def __contains__(self, car):
        return car in self._cars

    def __len__(self):
        return len(self._cars)

    @property
    def cars(self):
        return list(self._cars)

    def toggle(self, car):
        """Add or remove. Returns False if the list is already full."""
        if car in self._cars:
            self._cars.remove(car)
            return True
        if len(self._cars) >= self.MAX:
            return False
        self._cars.append(car)
        return True

    def clear(self):
        self._cars.clear()
