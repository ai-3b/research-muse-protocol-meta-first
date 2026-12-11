"""Optional caa funnel telemetry placeholder (disabled by default).

Same file slot as Spearworks for easy side-by-side Lab comparison; the
intermediate build does not report funnel events unless a Lab case
explicitly enables a real implementation.
"""


class Caa:
    def __init__(self, *args, **kwargs):
        pass

    def __getattr__(self, name):
        return lambda *a, **k: False
