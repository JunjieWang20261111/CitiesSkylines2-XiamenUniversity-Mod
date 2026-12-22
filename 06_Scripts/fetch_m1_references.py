"""
Fetch public-domain / CC-licensed high-resolution architectural reference photos
for M1 Qunxian Hall (群贤楼 + 中央草坪广场 + 陈嘉庚铜像) from Wikimedia Commons API.
All downloaded images are saved strictly as modeling reference only.
"""

import json
import os
import re
import time
import urllib.parse
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_ROOT, "01_Reference_Design", "M1_QunxianHall_Photos")

HEADERS = {
    "User-Agent": "XMU-CS2-Mod-ReferenceBot/1.0 (https://commons.wikimedia.org; educational architecture reference)"
}


def api_get(params: dict) -> dict:
    params["format"] = "json"
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    # 1) All files in Category:Qunxian_Building_Complex
    data = api_get({
        "action": "query",
        "list": "categorymembers",
        "cmtitle": "Category:Qunxian_Building_Complex",
        "cmtype": "file",
        "cmlimit": 50,
    })
    qunxian_files = [m["title"] for m in data.get("query", {}).get("categorymembers", [])]

    # 2) Selected extra aerial / facade / overview files from Category:Xiamen_University
    extra_files = [
        "File:XMU Facade.jpg",
        "File:廈門大學校園俯瞰圖.jpg",
        "File:View from Shimao Cross-Strait Plaza 1.jpg",
        "File:Xiamen University 07072-Xiamen (48813832448).jpg",
        "File:Xiamen University 07118-Xiamen (48814334392).jpg",
        "File:Xiamen University 07222-Xiamen (48814343382).jpg",
        "File:XiamenUniversitypanoramicMay2010.jpg",
    ]

    all_titles = list(dict.fromkeys(qunxian_files + extra_files))

    records = []
    for i in range(0, len(all_titles), 20):
        batch = all_titles[i : i + 20]
        info = api_get({
            "action": "query",
            "titles": "|".join(batch),
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
        })
        pages = info.get("query", {}).get("pages", {})
        for _, page in pages.items():
            title = page.get("title", "")
            ii = (page.get("imageinfo") or [{}])[0]
            if not ii.get("url"):
                continue
            meta = ii.get("extmetadata", {})
            desc = re.sub(r"<[^>]+>", "", meta.get("ImageDescription", {}).get("value", "")).strip()
            lic = meta.get("LicenseShortName", {}).get("value", "Unknown")
            author = re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", "")).strip()
            records.append({
                "title": title,
                "url": ii["url"],
                "descriptionurl": ii.get("descriptionurl", ""),
                "width": ii.get("width", 0),
                "height": ii.get("height", 0),
                "size": ii.get("size", 0),
                "mime": ii.get("mime", ""),
                "license": lic,
                "author": author[:80],
                "desc": desc[:160].replace("\n", " "),
                "from_qunxian_cat": title in qunxian_files,
            })

    records.sort(key=lambda r: (not r["from_qunxian_cat"], -(r["width"] * r["height"])))

    downloaded = []
    for idx, r in enumerate(records, 1):
        ext = os.path.splitext(urllib.parse.urlparse(r["url"]).path)[1].lower() or ".jpg"
        stem = r["title"].replace("File:", "")
        stem = os.path.splitext(stem)[0]
        safe_stem = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff_-]+", "_", stem)[:58].strip("_")
        fname = f"{idx:02d}_{safe_stem}{ext}"
        fpath = os.path.join(OUT_DIR, fname)
        try:
            if not os.path.isfile(fpath) or os.path.getsize(fpath) < 1000:
                req = urllib.request.Request(r["url"], headers=HEADERS)
                with urllib.request.urlopen(req, timeout=30) as resp:
                    blob = resp.read()
                with open(fpath, "wb") as f:
                    f.write(blob)
                time.sleep(0.35)
            r["local_file"] = fname
            r["disk_bytes"] = os.path.getsize(fpath)
            downloaded.append(r)
            w, h, kb, lic = r["width"], r["height"], r["disk_bytes"] // 1024, r["license"]
            print(f"[OK] {fname} ({w}x{h}, {kb} KB) | {lic}")
        except Exception as e:
            print(f"[FAIL] {r['title']}: {e}")

    md_path = os.path.join(OUT_DIR, "00_Reference_Index.md")
    lines = [
        "# M1 群贤楼公开渠道参考图索引（Wikimedia Commons）",
        "",
        "> 以下图片全部采集自公开免登录的维基共享资源（Wikimedia Commons），**仅作为建模比例与细节对照参考**（最终 3D 模型与贴图 100% 原创制作）。",
        "",
        "| 编号 | 本地文件名 | 分辨率 | 大小 | 协议 | 说明 / 来源 |",
        "| :---: | :--- | :---: | :---: | :---: | :--- |",
    ]
    for idx, r in enumerate(downloaded, 1):
        w, h, kb = r["width"], r["height"], r["disk_bytes"] // 1024
        desc = r["desc"].replace("|", "/")
        lines.append(
            f"| {idx:02d} | `{r['local_file']}` | {w}×{h} | {kb} KB | {r['license']} | [{r['title']}]({r['descriptionurl']}) {desc} |"
        )

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\n[DONE] Saved {len(downloaded)} photos + index to {md_path}")


if __name__ == "__main__":
    main()
