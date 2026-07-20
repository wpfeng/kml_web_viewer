#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KML/KMZ 浏览器与绘制编辑器 —— 本地服务
=====================================
功能：
  1. 提供网页（index.html）：全球地图底图、加载本地 KML/KMZ、手绘点/线/面；
  2. /api/save 接口：把网页端导出的 KML 文本保存到本机 saved_kml/ 目录。

依赖（开源库）：
  pip install flask          # 必需：本地 HTTP 服务
  前端库（Leaflet / leaflet-draw / togeojson / jszip）均通过 CDN 加载，无需 pip 安装。

启动：
  python serve.py            # 默认 http://127.0.0.1:5000
  python serve.py --port 8080 --host 0.0.0.0
"""
import argparse
import datetime
import os
import re
import urllib.parse
import urllib.request

from flask import Flask, jsonify, request, send_file, send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_DIR = os.path.join(BASE_DIR, "saved_kml")
os.makedirs(SAVE_DIR, exist_ok=True)

app = Flask(__name__, static_folder=None)


@app.route("/")
def index():
    """返回地图页面。"""
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/api/save", methods=["POST"])
def save_kml():
    """接收前端 KML 文本并写入本地 saved_kml/ 目录。"""
    data = request.get_json(silent=True) or {}
    kml_text = data.get("kml", "")
    if not kml_text.strip():
        return jsonify({"error": "KML 内容为空"}), 400

    # 允许前端指定文件名，做安全过滤；否则按时间戳命名
    raw_name = data.get("filename", "")
    if raw_name:
        safe_name = re.sub(r"[^\w\-.一-鿿]", "_", raw_name)
        if not safe_name.lower().endswith(".kml"):
            safe_name += ".kml"
    else:
        safe_name = "export_%s.kml" % datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    out_path = os.path.join(SAVE_DIR, safe_name)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(kml_text)
    return jsonify({"ok": True, "path": out_path})


@app.route("/api/localfile")
def localfile():
    """按绝对路径读取本机图片，供 KML 中 <GroundOverlay> 的 <href> 引用。

    仅限常见图片扩展名；本接口面向本机单人使用场景。
    """
    path = request.args.get("path", "")
    if not path.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp")):
        return jsonify({"error": "仅支持图片文件"}), 400
    if not os.path.isfile(path):
        return jsonify({"error": "文件不存在: %s" % path}), 404
    return send_file(path)


# 代理下载允许的目标域名（防止服务被当作开放代理滥用，可按需扩充）
PROXY_ALLOWED_SUFFIXES = (".usgs.gov", "usgs.gov")


@app.route("/api/proxy")
def proxy():
    """代理下载远端 KML/KMZ（用于 NetworkLink 目标站点不允许浏览器跨域时）。"""
    url = request.args.get("url", "")
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    if not url.startswith(("http://", "https://")):
        return jsonify({"error": "仅支持 http(s) 地址"}), 400
    if not any(host == s.lstrip(".") or host.endswith(s) for s in PROXY_ALLOWED_SUFFIXES):
        return jsonify({"error": "域名不在允许列表: %s" % host}), 403
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "kml-editor/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
            ctype = resp.headers.get("Content-Type", "application/octet-stream")
        return data, 200, {"Content-Type": ctype}
    except Exception as e:
        return jsonify({"error": "下载失败: %s" % e}), 502


@app.route("/api/list", methods=["GET"])
def list_saved():
    """列出 saved_kml/ 下已保存的 KML 文件（便于核对）。"""
    files = sorted(f for f in os.listdir(SAVE_DIR) if f.lower().endswith(".kml"))
    return jsonify({"dir": SAVE_DIR, "files": files})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="KML/KMZ 浏览与绘制编辑服务")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址，默认 127.0.0.1")
    parser.add_argument("--port", type=int, default=5000, help="端口，默认 5000")
    args = parser.parse_args()
    print("打开浏览器访问: http://%s:%d" % (args.host, args.port))
    print("KML 保存目录  : %s" % SAVE_DIR)
    app.run(host=args.host, port=args.port, debug=False)
