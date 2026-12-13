#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JLPT N3 問題5 - 本地伺服器

啟動方式：
  python server.py

然後在瀏覽器開啟：
  http://localhost:8000

作用：提供靜態檔案（index.html）與題庫 JSON（jlpt_n3_usage_bank.json），
      避免瀏覽器直接開啟 HTML 時因 CORS 限制無法讀取 JSON。
"""

import http.server
import socketserver
import os
import sys

PORT = 8000
DIRECTORY = os.path.dirname(os.path.abspath(__file__))


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def end_headers(self):
        # 允許跨域，確保 fetch() 能讀取 JSON
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()


def main():
    os.chdir(DIRECTORY)
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"伺服器已啟動：http://localhost:{PORT}")
        print("請在瀏覽器開啟上述網址即可開始作答。")
        print("按 Ctrl+C 停止伺服器。")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n伺服器已停止。")


if __name__ == "__main__":
    main()
