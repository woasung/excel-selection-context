from excel_selection_context.bridge_store import delete_bridge_info, load_bridge_info, write_bridge_info
from excel_selection_context.models import BridgeInfo


def test_bridge_store_round_trip(tmp_path) -> None:
    target = tmp_path / "bridge.json"
    info = BridgeInfo(pid=123, port=456, token="secret")

    write_bridge_info(info, path=target)
    loaded = load_bridge_info(path=target)

    assert loaded is not None
    assert loaded.pid == 123
    assert loaded.port == 456
    assert loaded.token == "secret"

    delete_bridge_info(path=target)
    assert load_bridge_info(path=target) is None
