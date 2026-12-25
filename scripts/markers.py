"""Convert the COROS marker tool's text response into replay media entries."""

import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def parse(text, start):
    if text.startswith('"'):
        text = json.loads(text)
    if text.strip() == "No markers recorded for this activity.":
        return []
    lines = text.splitlines()
    count = re.search(r"(\d+) markers?\)", lines[0])
    if not count:
        raise ValueError("无法识别 COROS 标记格式，请手动核对")
    if start.tzinfo is None:
        raise ValueError("起始时间需要时区")
    rows = []
    stamp = None
    seen = 0
    for line in lines[1:]:
        m = re.match(r"^\d+\. (\d\d:\d\d:\d\d) .+?(?:\((.*?)\))? at ", line)
        if m:
            seen += 1
            time = datetime.strptime(m[1], "%H:%M:%S").time()
            moment = datetime.combine(start.date(), time, tzinfo=start.tzinfo)
            while moment < (stamp or start) - timedelta(seconds=60):
                moment += timedelta(days=1)
            stamp = moment
            title = m[2] or "沿途记录"
        elif "Media:" in line:
            hit = re.fullmatch(r"\s*Media: (photo|video) (https://\S+)\s*", line)
            if not hit or stamp is None:
                raise ValueError("存在不可下载或未知的媒体条目，请核对并报告")
            url = hit[2]
            address = urlparse(url)
            if (
                address.hostname != "osssts.coros.com"
                or address.port not in (None, 443)
                or address.username
            ):
                raise ValueError("请核实媒体下载域名")
            ext = ".mp4" if hit[1] == "video" else ".jpg"
            rows.append(
                (
                    url,
                    dict(
                        path=f"media-{len(rows) + 1:03d}" + ext,
                        time=stamp.isoformat(),
                        title=title,
                    ),
                )
            )
    if seen != int(count[1]):
        raise ValueError("标记数不符，请核对原文")
    return rows


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("start", type=datetime.fromisoformat)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--list-only", action="store_true")
    args = cli.parse_args()
    rows = parse(sys.stdin.buffer.read().decode("utf-8-sig").strip(), args.start)
    manifest = [m for _, m in rows]
    if not args.list_only:
        args.folder.mkdir(parents=True, exist_ok=False)
        opener = build_opener(NoRedirect())
        for url, m in rows:
            dest = args.folder / m["path"]
            try:
                with opener.open(url, timeout=60) as response, dest.open("xb") as f:
                    shutil.copyfileobj(response, f)
            except Exception:
                raise RuntimeError(
                    "媒体下载失败，请核对签名有效期和网络权限 " + dest.name
                ) from None
        (args.folder / "media.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf8"
        )
    print(json.dumps(manifest, ensure_ascii=False))


if __name__ == "__main__":
    main()
