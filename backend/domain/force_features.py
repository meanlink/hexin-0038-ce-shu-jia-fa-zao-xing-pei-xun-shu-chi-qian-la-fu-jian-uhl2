from statistics import mean

FEATURES = ("steady_load", "load_spike", "unload_drag")


def summarize(values):
    steady = mean(values[1:5])
    return steady, max(values[1:6]) - steady, mean(values[6:])
