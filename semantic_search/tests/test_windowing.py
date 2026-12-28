from search_provider.windowing import Frame, sample, split_windows

S = 1_000_000_000
T0 = 1_793_707_200 * S


def frames(*seconds: float) -> list[Frame]:
    return [Frame(T0 + round(s * S), b"") for s in seconds]


def test_sampling_keeps_the_first_frame_of_each_interval():
    assert list(sample(frames(0, 0.1, 0.2, 0.3, 0.4), fps=5)) == frames(0, 0.2, 0.4)


def test_sampling_keeps_every_frame_of_a_slower_topic():
    assert list(sample(frames(0, 1, 2), fps=5)) == frames(0, 1, 2)


def test_a_frame_on_the_boundary_opens_the_next_window():
    first, second = split_windows(frames(0, 4.9, 5, 9), window_s=5)

    assert (first.ordinal, first.start_ns, first.end_ns) == (0, T0, T0 + 5 * S)
    assert first.frames == frames(0, 4.9)
    assert (second.ordinal, second.start_ns, second.end_ns) == (
        1,
        T0 + 5 * S,
        T0 + 10 * S,
    )
    assert second.frames == frames(5, 9)


def test_ordinals_and_bounds_are_integers():
    # A float ordinal changes the point ids, and a float can't hold a timestamp exactly.
    _, window = split_windows(frames(0, 2.5), window_s=2.5)

    values = (window.ordinal, window.start_ns, window.end_ns)
    assert values == (1, T0 + 2_500_000_000, T0 + 5 * S)
    assert all(type(value) is int for value in values)


def test_a_gap_skips_ordinals():
    """
    If a window has no frames, its ordinal is skipped.
    """
    assert [w.ordinal for w in split_windows(frames(0, 12), window_s=5)] == [0, 2]


def test_no_frames_no_windows():
    assert list(split_windows(sample([], fps=5), window_s=5)) == []
