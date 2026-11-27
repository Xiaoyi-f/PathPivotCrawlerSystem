"""
本地存储测试

覆盖 save_raw / append_raw / save_clean_csv / save_clean_json 及并发写文件不冲突
"""
import glob
import json
import os
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from app.storage.local import LocalStorage


def test_save_raw_writes_file(temp_dir):
    st = LocalStorage(raw_dir=temp_dir, clean_dir=temp_dir)
    path = st.save_raw("guopin", [{"job_title": "测试"}])
    assert os.path.exists(path)
    data = json.load(open(path, encoding="utf-8"))
    assert data[0]["job_title"] == "测试"


def test_save_raw_empty_returns_empty_path(temp_dir):
    st = LocalStorage(raw_dir=temp_dir, clean_dir=temp_dir)
    path = st.save_raw("guopin", [])
    assert path.endswith("empty.json")


def test_append_raw_merges_same_day(temp_dir):
    st = LocalStorage(raw_dir=temp_dir, clean_dir=temp_dir)
    st.append_raw("zhilian", [{"job_title": "a"}])
    st.append_raw("zhilian", [{"job_title": "b"}])
    files = glob.glob(os.path.join(temp_dir, "zhilian_*.json"))
    data = json.load(open(files[0], encoding="utf-8"))
    assert len(data) == 2


def test_save_clean_csv_and_json(temp_dir):
    st = LocalStorage(raw_dir=temp_dir, clean_dir=temp_dir)
    df = pd.DataFrame([{"a": 1, "b": 2}])
    csv_path = st.save_clean_csv("out.csv", df)
    json_path = st.save_clean_json("out.json", [{"a": 1}])
    assert os.path.exists(csv_path)
    assert os.path.exists(json_path)


def test_concurrent_save_raw_no_filename_collision(temp_dir):
    st = LocalStorage(raw_dir=temp_dir, clean_dir=temp_dir)

    def write(i):
        return st.save_raw("guopin", [{"job_title": "job%d" % i}])

    with ThreadPoolExecutor(max_workers=8) as pool:
        paths = list(pool.map(write, range(8)))

    files = glob.glob(os.path.join(temp_dir, "guopin_*.json"))
    assert len(files) == 8
    assert len(set(files)) == len(files)


def test_concurrent_append_raw_no_data_loss(temp_dir):
    st = LocalStorage(raw_dir=temp_dir, clean_dir=temp_dir)

    def append(i):
        return st.append_raw("job51", [{"job_title": "z%d" % i}])

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(append, range(8)))

    files = glob.glob(os.path.join(temp_dir, "job51_*.json"))
    data = json.load(open(files[0], encoding="utf-8"))
    assert len(data) == 8
