from app.ingest.parser import parse


def test_basic_srt():
    cues = parse("1\n00:00:01,000 --> 00:00:04,000\nHello world\n")
    assert len(cues) == 1
    assert cues[0].text == "Hello world"
    assert cues[0].start_ms == 1000
    assert cues[0].end_ms == 4000


def test_crlf_line_endings():
    cues = parse("1\r\n00:00:01,000 --> 00:00:04,000\r\nHello world\r\n")
    assert len(cues) == 1
    assert cues[0].text == "Hello world"


def test_bom_stripped():
    cues = parse("﻿1\n00:00:01,000 --> 00:00:04,000\nHello world\n")
    assert len(cues) == 1
    assert cues[0].text == "Hello world"


def test_multiline_cue():
    cues = parse("1\n00:00:01,000 --> 00:00:04,000\nHello\nworld\n")
    assert len(cues) == 1
    assert cues[0].text == "Hello world"


def test_html_stripped():
    cues = parse("1\n00:00:01,000 --> 00:00:04,000\n<i>Hello</i> <b>world</b>\n")
    assert len(cues) == 1
    assert cues[0].text == "Hello world"


def test_speaker_extracted():
    cues = parse("1\n00:00:01,000 --> 00:00:04,000\nShabab: Hello world\n")
    assert cues[0].speaker == "Shabab"
    assert cues[0].text == "Hello world"


def test_no_speaker_is_empty():
    cues = parse("1\n00:00:01,000 --> 00:00:04,000\nHello world\n")
    assert cues[0].speaker == ""


def test_vtt_dot_timestamp():
    cues = parse("1\n00:00:01.000 --> 00:00:04.500\nHello world\n")
    assert len(cues) == 1
    assert cues[0].start_ms == 1000
    assert cues[0].end_ms == 4500


def test_out_of_order_sorted():
    text = (
        "2\n00:00:04,000 --> 00:00:07,000\nSecond\n\n"
        "1\n00:00:01,000 --> 00:00:03,000\nFirst\n"
    )
    cues = parse(text)
    assert len(cues) == 2
    assert cues[0].text == "First"
    assert cues[1].text == "Second"
    assert cues[0].idx == 0
    assert cues[1].idx == 1


def test_sequence_numbers_ignored():
    text = "42\n00:00:01,000 --> 00:00:04,000\nHello\n"
    cues = parse(text)
    assert len(cues) == 1
    assert cues[0].text == "Hello"


def test_empty_cue_skipped():
    text = (
        "1\n00:00:01,000 --> 00:00:04,000\n\n"
        "2\n00:00:04,000 --> 00:00:07,000\nHello\n"
    )
    cues = parse(text)
    assert len(cues) == 1
    assert cues[0].text == "Hello"


def test_indices_stable_after_sort():
    text = (
        "1\n00:00:03,000 --> 00:00:05,000\nThird\n\n"
        "2\n00:00:01,000 --> 00:00:02,000\nFirst\n\n"
        "3\n00:00:02,000 --> 00:00:03,000\nSecond\n"
    )
    cues = parse(text)
    assert [c.idx for c in cues] == [0, 1, 2]
    assert [c.text for c in cues] == ["First", "Second", "Third"]
