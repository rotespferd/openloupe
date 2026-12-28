"""Stand-in for the serial connection in tests of the device worker."""


class FakeDevice:
    """A Live S without input; tests override what they observe.

    Tests add a protocol.TouchEvent to touches for every begin and end they need.
    """

    def __init__(self, path, stop):
        self.touches = []

    def connect(self):
        pass

    def version(self):
        return "0.1.4"

    def draw(self, tiles, previous):
        pass

    def poll(self):
        pass

    def vibrate(self):
        pass

    def take_touches(self):
        touches, self.touches = self.touches, []
        return touches

    def close(self):
        pass
