"""Tiny router so the sample needs no third-party web framework."""
class App:
    def __init__(self):
        self.routes = {}

    def route(self, path, methods=("GET",)):
        def deco(fn):
            for m in methods:
                self.routes[(m, path)] = fn  # a second registration silently replaces the first
            return fn
        return deco


app = App()
