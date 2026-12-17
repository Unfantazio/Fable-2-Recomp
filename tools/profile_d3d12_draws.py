"""Count recorded D3D12 draw calls by target and viewport in RenderDoc XML.

These are API calls, not GPU timings. Command lists may be replayed multiple
times. Viewport sizes describe draw state, not the physical display.
"""
import argparse
from collections import Counter
import xml.etree.ElementTree as ET


def summarize(path):
    states = {}
    counts = Counter()
    stack = []
    for event, node in ET.iterparse(path, events=("start", "end")):
        if event == "start":
            stack.append(node)
            continue
        stack.pop()
        if node.tag != "chunk":
            continue
        name = node.get("name", "")
        if name.startswith("ID3D12GraphicsCommandList::"):
            op = name.split("::")[-1]
            cmd = node.findtext("./*[@name='pCommandList']")
            if op == "Reset":
                cmd = node.findtext("./*[@name='CommandList']", cmd)
            state = states.setdefault(cmd, {})
            if op == "Reset":
                state.clear()
            elif op == "OMSetRenderTargets":
                state["targets"] = tuple(e.text for e in node.findall(".//ResourceId[@name='Resource']"))
            elif op == "RSSetViewports":
                sizes = [(v.findtext("*[@name='Width']"), v.findtext("*[@name='Height']"))
                         for v in node.findall("./array[@name='pViewports']/struct")]
                state["viewports"] = tuple(sizes)
            elif op in ("DrawInstanced", "DrawIndexedInstanced"):
                counts[state.get("targets", ()), state.get("viewports", ())] += 1
        if stack:
            stack[-1].remove(node)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml")
    args = parser.parse_args()
    groups = summarize(args.xml)
    print("Recorded draws:", sum(groups.values()))
    for (targets, sizes), count in groups.most_common(10):
        print(count, targets, sizes)
