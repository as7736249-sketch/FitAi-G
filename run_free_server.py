#!/usr/bin/env python3
"""Run FitForge AI in free local mode. No paid APIs required."""
from backend_python.server import init_db, Handler, ROOT
from http.server import ThreadingHTTPServer
import os
if __name__ == '__main__':
    init_db(); os.chdir(ROOT)
    print('FitForge AI FREE local mode: http://localhost:8000')
    print('No paid services required. Data is stored locally in SQLite.')
    ThreadingHTTPServer(('0.0.0.0', 8000), Handler).serve_forever()
