"""Offline regression tests for the experimental raw IR bridge."""

import importlib
import json
import queue
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib import error

import pytest

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "host"),
)

bridge = importlib.import_module("pironman_ir_raw_v06")


@pytest.fixture(autouse=True)
def reset_stop_event():
    """Prevent global shutdown state leaking between tests."""
    bridge.STOP.clear()
    yield
    bridge.STOP.clear()


def test_receiver_discovery():
    names = [
        "/sys/class/rc/rc0",
        "/sys/class/rc/rc1",
        "/sys/class/rc/rc2",
        "/sys/class/rc/rc3",
        "/sys/class/rc/rc4",
    ]

    paths = {}

    for name in names:
        rc = MagicMock()
        device = MagicMock()
        device.resolve.return_value = "/devices/platform/ir-receiver@0"
        rc.__truediv__.return_value = device

        item = MagicMock()
        item.name = "lirc0"
        rc.glob.return_value = [item]

        paths[name] = rc

    paths[names[1]].__truediv__.return_value.resolve.return_value = "/devices/unrelated"

    paths[names[2]].__truediv__.return_value.resolve.side_effect = OSError(
        "receiver disappeared"
    )

    paths[names[3]].glob.return_value = [MagicMock(name="non-character")]
    paths[names[3]].glob.return_value[0].name = "lirc1"

    dev = MagicMock()

    def dev_path(name):
        node = MagicMock()
        node.is_char_device.return_value = name == "lirc0"
        node.__str__.return_value = f"/dev/{name}"
        return node

    dev.__truediv__.side_effect = dev_path

    with (
        patch.object(
            bridge.glob,
            "glob",
            return_value=names,
        ),
        patch.object(
            bridge,
            "Path",
            side_effect=lambda name: dev if name == "/dev" else paths[name],
        ),
    ):
        assert bridge.find_receivers() == ["/dev/lirc0"]


@pytest.mark.parametrize(
    "url,expected",
    [
        ("http://localhost:8123/", "http://localhost:8123"),
        ("https://example.test", "https://example.test"),
        ("http://192.0.2.10:8123", "http://192.0.2.10:8123"),
        ("http://[::1]:8123/", "http://[::1]:8123"),
    ],
)
def test_valid_urls(url, expected):
    assert bridge.validate_url(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.test",
        "http://",
        "http://user@example.test",
        "http://user:password@example.test",
        "http://example.test?query=1",
        "http://example.test#fragment",
        "http://example.test/api",
        "not-a-url",
    ],
)
def test_invalid_urls(url):
    with pytest.raises(ValueError):
        bridge.validate_url(url)


def test_token_permissions(tmp_path, caplog):
    token = tmp_path / "token"

    token.write_text(" synthetic-test-token \n")
    token.chmod(0o600)

    assert bridge.token_from_file(str(token)) == ("synthetic-test-token")

    token.chmod(0o644)

    assert bridge.token_from_file(str(token)) == ("synthetic-test-token")

    assert "permissions are broad" in caplog.text
    assert "synthetic-test-token" not in caplog.text


def test_invalid_token_files(tmp_path):
    with pytest.raises(ValueError, match="regular file"):
        bridge.token_from_file(str(tmp_path))

    token = tmp_path / "empty-token"
    token.write_text(" \n")
    token.chmod(0o600)

    with pytest.raises(ValueError, match="empty"):
        bridge.token_from_file(str(token))

    with pytest.raises(FileNotFoundError):
        bridge.token_from_file(str(tmp_path / "missing-token"))


def test_frame_carrier_and_invalid_words():
    frames = bridge.Frames(
        min_edges=2,
        max_edges=4,
    )

    for carrier in (19999, 100001):
        assert frames.ingest(bridge.FREQUENCY | carrier) == []
        assert frames.carrier is None

    for carrier in (20000, 38000, 100000):
        assert frames.ingest(bridge.FREQUENCY | carrier) == []
        assert frames.carrier == carrier

    assert frames.ingest(bridge.SPACE | 500) == []
    assert frames.timings == []

    assert frames.ingest(bridge.PULSE) == []
    assert frames.ingest(0x05000001) == []

    frames.ingest(bridge.PULSE | 500)
    frames.ingest(bridge.PULSE | 400)

    assert frames.timings == [900]

    frames.ingest(bridge.SPACE | 400)
    frames.ingest(bridge.SPACE | 500)

    assert frames.timings == [900, -900]

    assert frames.ingest(bridge.TIMEOUT) == [
        {
            "timings": [900, -900],
            "modulation": 100000,
        }
    ]

    assert frames.timings == []
    assert frames.ingest(bridge.TIMEOUT) == []


@pytest.mark.parametrize(
    "timings",
    [
        [],
        [100],
        [100, 200],
        [-100, -200],
        [100, -100, 100, -100, 100],
    ],
)
def test_invalid_frame_flush(timings):
    frames = bridge.Frames(
        min_edges=2,
        max_edges=4,
    )
    frames.timings = list(timings)

    assert frames.flush() is None
    assert frames.timings == []


def test_frame_maximum_edges():
    frames = bridge.Frames(
        min_edges=2,
        max_edges=4,
    )

    for word in [
        bridge.PULSE | 100,
        bridge.SPACE | 100,
        bridge.PULSE | 100,
        bridge.SPACE | 100,
        bridge.PULSE | 100,
    ]:
        assert frames.ingest(word) == []

    assert frames.timings == []

    assert frames.ingest(bridge.TIMEOUT) == []


def sample_event():
    return {
        "device_id": "test-device",
        "timings": [900, -900] * 4,
        "modulation": 38000,
    }


def test_sender_success():
    outbox = queue.Queue()
    event = sample_event()
    outbox.put(event)

    bridge.STOP.set()

    with patch.object(bridge.request, "urlopen") as urlopen:
        bridge.sender(
            "http://example.test",
            "synthetic-token",
            outbox,
        )

    req = urlopen.call_args.args[0]

    assert req.full_url == ("http://example.test/api/events/" + bridge.EVENT_NAME)

    assert req.get_method() == "POST"
    assert req.get_header("Authorization") == ("Bearer synthetic-token")
    assert req.get_header("Content-type") == ("application/json")
    assert json.loads(req.data) == event

    assert urlopen.call_args.kwargs == {"timeout": 4}

    assert outbox.empty()
    assert outbox.unfinished_tasks == 0


@pytest.mark.parametrize(
    "failure,message",
    [
        (
            error.HTTPError(
                "http://example.test",
                401,
                "Unauthorized",
                {},
                None,
            ),
            "HTTP 401",
        ),
        (
            error.URLError("offline"),
            "Unable to send raw signal",
        ),
        (
            TimeoutError("timeout"),
            "Unable to send raw signal",
        ),
        (
            OSError("connection lost"),
            "Unable to send raw signal",
        ),
    ],
)
def test_sender_failure(failure, message, caplog):
    outbox = queue.Queue()
    outbox.put(sample_event())

    bridge.STOP.set()

    with patch.object(
        bridge.request,
        "urlopen",
        side_effect=failure,
    ):
        bridge.sender(
            "http://example.test",
            "synthetic-token",
            outbox,
        )

    assert message in caplog.text
    assert outbox.empty()
    assert outbox.unfinished_tasks == 0
    assert "synthetic-token" not in caplog.text


def test_sender_empty_queue_shutdown():
    outbox = MagicMock()

    def empty_queue(*args, **kwargs):
        bridge.STOP.set()
        raise queue.Empty

    outbox.get.side_effect = empty_queue
    outbox.empty.return_value = True

    bridge.sender(
        "http://example.test",
        "synthetic-token",
        outbox,
    )

    outbox.get.assert_called_once_with(timeout=0.25)
    outbox.task_done.assert_not_called()


def frame_bytes():
    words = [
        bridge.FREQUENCY | 38000,
        *(
            word
            for _ in range(4)
            for word in (
                bridge.PULSE | 900,
                bridge.SPACE | 900,
            )
        ),
        bridge.TIMEOUT,
    ]

    return b"".join(bridge.LIRC_WORD.pack(word) for word in words)


@pytest.mark.parametrize("print_json", [True, False])
def test_listener_partial_records(
    print_json,
    capsys,
    caplog,
):
    caplog.set_level("INFO")

    raw = frame_bytes()
    chunks = iter(
        [
            raw[:3],
            BlockingIOError(),
            raw[3:11],
            raw[11:],
        ]
    )

    def read(*args):
        try:
            value = next(chunks)
        except StopIteration:
            bridge.STOP.set()
            raise BlockingIOError from None

        if isinstance(value, Exception):
            raise value

        return value

    outbox = queue.Queue()

    polls = iter([([], [], [])])

    def poll(*args):
        return next(
            polls,
            ([42], [], []),
        )

    with (
        patch.object(
            bridge.os,
            "open",
            return_value=42,
        ),
        patch.object(
            bridge.os,
            "read",
            side_effect=read,
        ),
        patch.object(
            bridge.os,
            "close",
        ) as close,
        patch.object(
            bridge.select,
            "select",
            side_effect=poll,
        ),
    ):
        bridge.listen(
            "/dev/test-lirc",
            "test-device",
            bridge.Frames(),
            outbox,
            print_json,
        )

    close.assert_called_once_with(42)

    event = outbox.get_nowait()

    assert event["device_id"] == "test-device"
    assert event["timings"] == [900, -900] * 4
    assert event["modulation"] == 38000
    assert event["timestamp"].endswith("+00:00")

    output = capsys.readouterr().out

    if print_json:
        assert json.loads(output) == event
    else:
        assert output == ""
        assert "Captured raw frame" in caplog.text


def test_listener_disconnect():
    with (
        patch.object(
            bridge.os,
            "open",
            return_value=42,
        ),
        patch.object(
            bridge.os,
            "read",
            return_value=b"",
        ),
        patch.object(
            bridge.os,
            "close",
        ) as close,
        patch.object(
            bridge.select,
            "select",
            return_value=([42], [], []),
        ),
    ):
        with pytest.raises(OSError, match="disconnected"):
            bridge.listen(
                "/dev/test-lirc",
                "test-device",
                bridge.Frames(),
                None,
                False,
            )

    close.assert_called_once_with(42)


@pytest.mark.parametrize("use_queue", [True, False])
def test_listener_full_queue(use_queue, caplog):
    outbox = queue.Queue(maxsize=1)
    outbox.put({"original": True})

    def read(*args):
        bridge.STOP.set()
        return frame_bytes()

    with (
        patch.object(
            bridge.os,
            "open",
            return_value=42,
        ),
        patch.object(
            bridge.os,
            "read",
            side_effect=read,
        ),
        patch.object(bridge.os, "close"),
        patch.object(
            bridge.select,
            "select",
            return_value=([42], [], []),
        ),
    ):
        bridge.listen(
            "/dev/test-lirc",
            "test-device",
            bridge.Frames(),
            outbox if use_queue else None,
            False,
        )

    assert outbox.get_nowait() == {"original": True}

    assert outbox.empty()

    if use_queue:
        assert "send queue full" in caplog.text


def run_main(arguments):
    with patch.object(
        sys,
        "argv",
        ["pironman-ir", *arguments],
    ):
        return bridge.main()


@pytest.mark.parametrize(
    "devices,expected",
    [
        ([], "No gpio_ir_recv"),
        (["/dev/lirc0"], "/dev/lirc0"),
    ],
)
def test_cli_list_devices(devices, expected, capsys):
    with patch.object(
        bridge,
        "find_receivers",
        return_value=devices,
    ):
        assert run_main(["--list-devices"]) == 0

    assert expected in capsys.readouterr().out


@pytest.mark.parametrize(
    "arguments",
    [
        ["--gap-us", "2999"],
        ["--reconnect-seconds", "0"],
        ["--device-id", " "],
        ["--ha-url", "http://example.test"],
        ["--token-file", "/tmp/synthetic-token"],
        [
            "--ha-url",
            "ftp://example.test",
            "--token-file",
            "/tmp/synthetic-token",
        ],
    ],
)
def test_cli_invalid_arguments(arguments):
    with pytest.raises(SystemExit) as exc:
        run_main(arguments)

    assert exc.value.code == 2


def test_cli_missing_token(tmp_path):
    with pytest.raises(SystemExit) as exc:
        run_main(
            [
                "--ha-url",
                "http://example.test",
                "--token-file",
                str(tmp_path / "missing"),
            ]
        )

    assert exc.value.code == 2


def test_cli_print_only_and_shutdown():
    def listen(*args):
        bridge.STOP.set()

    with (
        patch.object(
            bridge,
            "listen",
            side_effect=listen,
        ) as listener,
        patch.object(
            bridge.signal,
            "signal",
        ) as register_signal,
    ):
        assert (
            run_main(
                [
                    "--device",
                    "/dev/test-lirc",
                    "--device-id",
                    "test-device",
                    "--gap-us",
                    "15000",
                    "--reconnect-seconds",
                    "0.001",
                ]
            )
            == 0
        )

    args = listener.call_args.args

    assert args[0] == "/dev/test-lirc"
    assert args[1] == "test-device"
    assert args[2].gap_us == 15000
    assert args[3] is None
    assert args[4] is True

    assert register_signal.call_count == 2

    bridge.STOP.clear()

    callback = register_signal.call_args.args[1]
    callback(None, None)

    assert bridge.STOP.is_set()


def test_cli_forwarding(tmp_path):
    token = tmp_path / "token"
    token.write_text("synthetic-token")
    token.chmod(0o600)

    thread = MagicMock()

    def listen(*args):
        bridge.STOP.set()

    with (
        patch.object(
            bridge,
            "listen",
            side_effect=listen,
        ) as listener,
        patch.object(
            bridge.threading,
            "Thread",
            return_value=thread,
        ) as constructor,
        patch.object(bridge.signal, "signal"),
    ):
        assert (
            run_main(
                [
                    "--device",
                    "/dev/test-lirc",
                    "--device-id",
                    "test-device",
                    "--ha-url",
                    "http://example.test/",
                    "--token-file",
                    str(token),
                    "--quiet",
                ]
            )
            == 0
        )

    kwargs = constructor.call_args.kwargs

    assert kwargs["target"] is bridge.sender
    assert kwargs["daemon"] is True

    url, auth, outbox = kwargs["args"]

    assert url == "http://example.test"
    assert auth == "synthetic-token"
    assert outbox.maxsize == 100

    thread.start.assert_called_once()

    assert listener.call_args.args[3] is outbox
    assert listener.call_args.args[4] is False


def test_cli_reconnect(caplog):
    failures = iter(
        [
            OSError("disconnected"),
            ValueError("invalid device"),
        ]
    )

    def listen(*args):
        try:
            failure = next(failures)
        except StopIteration:
            bridge.STOP.set()
            return

        raise failure

    with (
        patch.object(
            bridge,
            "find_receivers",
            side_effect=[
                [],
                ["/dev/lirc0", "/dev/lirc1"],
                ["/dev/lirc0"],
                ["/dev/lirc0"],
                ["/dev/lirc0"],
            ],
        ) as discovery,
        patch.object(
            bridge,
            "listen",
            side_effect=listen,
        ) as listener,
        patch.object(bridge.signal, "signal"),
    ):
        assert (
            run_main(
                [
                    "--device-id",
                    "test-device",
                    "--reconnect-seconds",
                    "0.001",
                ]
            )
            == 0
        )

    assert discovery.call_count == 5
    assert listener.call_count == 3

    assert "Expected one receiver" in caplog.text
    assert "Receiver disconnected or busy" in caplog.text
