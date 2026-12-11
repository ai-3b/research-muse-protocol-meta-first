"""Optional falco telemetry placeholder.

Spearworks ships a full falco reporter; the intermediate build keeps the
same file slot but sends nothing by default. Lab runs measure the protocol
without behaviour telemetry until a dedicated case decides otherwise.
"""


def send(*args, **kwargs):
    return False
