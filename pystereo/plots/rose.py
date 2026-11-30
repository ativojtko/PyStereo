from math import radians

from matplotlib.ticker import MaxNLocator, StrMethodFormatter

from ..core.calculations import plane_to_pole, pole_to_lower_hemisphere


ROSE_BIN_WIDTHS = (2, 4, 8, 10, 12, 15, 18, 20, 30, 36, 60)
DEFAULT_ROSE_BIN_WIDTH = 10


def rose_includes(item, measurement_type):
    """Check whether a measurement has the requested type and a usable azimuth."""
    if item["type"] != measurement_type:
        return False
    if measurement_type == "S":
        return item["inclination"] != 0
    return abs(item["inclination"]) != 90


def count_rose_azimuths(data, measurement_type, *, axial, bin_width=DEFAULT_ROSE_BIN_WIDTH):
    """Count azimuths in sectors over 180° for axial data or 360° for directional data."""
    period = 180 if axial else 360
    counts = [0] * len(range(0, period, bin_width))

    for item in data:
        if not rose_includes(item, measurement_type):
            continue

        azimuth = item["azimuth"]
        inclination = item["inclination"]

        if measurement_type == "S":
            if axial:
                azimuth -= 90
            else:
                azimuth, _ = plane_to_pole(azimuth, inclination)
        elif measurement_type == "P":
            if axial:
                azimuth -= 90
            else:
                azimuth, _ = pole_to_lower_hemisphere(azimuth, inclination)

        azimuth %= period
        sector_index = int(azimuth // bin_width)
        counts[sector_index] += 1

    return counts


def draw_rose(ax, data, measurement_type, *, axial, bin_width=DEFAULT_ROSE_BIN_WIDTH):
    """Draw a rose diagram with whole-number radial ticks and return its sample size.

    Trim the last sector to the period boundary and mirror axial sectors for display.
    Count each measurement once in the returned sample size.
    """
    counts = count_rose_azimuths(data, measurement_type, axial=axial, bin_width=bin_width)
    sample_size = sum(counts)
    peak = max(counts)
    period = 180 if axial else 360
    starts = list(range(0, period, bin_width))
    widths = [min(bin_width, period - start) for start in starts]

    if axial:
        starts = starts + [start + period for start in starts]
        widths = widths + widths
        counts = counts + counts

    ax.bar(
        [radians(start) for start in starts],
        counts,
        width=[radians(width) for width in widths],
        align="edge",
    )

    locator = MaxNLocator(nbins=5, integer=True, steps=[1, 2, 5, 10])
    ticks = locator.tick_values(0, max(1, peak))
    ax.set_yticks(ticks[1:])
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:.0f}"))
    ax.set_ylim(0, max(ticks[-1], peak * 1.05))
    ax.yaxis.grid(True, color="0.75", linewidth=0.7)
    return sample_size
