"""Regression tests for interleaved D3D12 recording and list reuse."""
from io import BytesIO
from pathlib import Path
import runpy

script = Path(__file__).resolve().parents[2] / "tools/profile_d3d12_draws.py"
summarize = runpy.run_path(str(script))["summarize"]


def chunk(op, cmd, payload=""):
    field = "CommandList" if op == "Reset" else "pCommandList"
    return (f'<chunk name="ID3D12GraphicsCommandList::{op}">'
            f'<ResourceId name="{field}">{cmd}</ResourceId>{payload}</chunk>')


def test_lists_keep_independent_state_until_reset():
    xml = "".join([
        chunk("OMSetRenderTargets", 1, '<ResourceId name="Resource">42</ResourceId>'),
        chunk("RSSetViewports", 1, '<array name="pViewports"><struct>'
              '<float name="Width">2240</float><float name="Height">288</float>'
              '</struct></array>'),
        chunk("OMSetRenderTargets", 2, '<ResourceId name="Resource">55</ResourceId>'),
        chunk("DrawInstanced", 1),
        chunk("DrawIndexedInstanced", 2),
        chunk("Reset", 1),
        chunk("DrawInstanced", 1),
        chunk("DrawInstanced", 2),
        chunk("Dispatch", 1),
    ])
    counts = summarize(BytesIO(f"<chunks>{xml}</chunks>".encode()))
    assert counts == {(("42",), (("2240", "288"),)): 1, (("55",), ()): 2, ((), ()): 1}
