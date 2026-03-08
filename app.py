# -*- coding: utf-8 -*-
"""
板块行情 API - 基于 AKShare 开源项目
https://github.com/akfamily/akshare

数据来源：主 同花顺(ths)，备 新浪/东财，最后 demo
"""
import re
import time
import traceback
import urllib.request

from flask import Flask, request, jsonify
from flask_cors import CORS

try:
    import akshare as ak
except ImportError:
    ak = None

# 新浪申万一级行业指数（备用，东财连接失败时使用）
SINA_SW_CODES = [
    ('sh801010', '农林牧渔'), ('sh801020', '煤炭'), ('sh801030', '石油石化'),
    ('sh801040', '有色金属'), ('sh801050', '电力设备'), ('sh801060', '国防军工'),
    ('sh801070', '汽车'), ('sh801080', '机械设备'), ('sh801090', '医药生物'),
    ('sh801100', '基础化工'), ('sh801110', '钢铁'), ('sh801120', '建筑装饰'),
    ('sh801130', '公用事业'), ('sh801140', '电子'), ('sh801150', '计算机'),
    ('sh801160', '家用电器'), ('sh801170', '环保'), ('sh801180', '传媒'),
    ('sh801190', '通信'), ('sh801200', '食品饮料'), ('sh801210', '银行'),
    ('sh801220', '非银金融'), ('sh801230', '房地产'), ('sh801240', '商贸零售'),
    ('sh801250', '交通运输'), ('sh801260', '社会服务'), ('sh801270', '综合'),
    ('sh801280', '轻工制造'), ('sh801290', '纺织服饰'), ('sh801300', '建筑材料')
]

# 网络全部失败时的静态示例（便于本地调试流程）
DEMO_INDUSTRY = [{'code': c[0], 'name': c[1], 'changePercent': 0, 'netFlow': 0} for c in SINA_SW_CODES]

app = Flask(__name__)
CORS(app)


@app.route('/')
def index():
    return jsonify({
        'name': 'AKShare 板块行情 API',
        'usage': 'GET /api/sector?type=industry|concept|region',
        'example': '/api/sector?type=industry'
    })


def _df_to_list(df):
    """将 DataFrame 转为 [{code, name, changePercent, netFlow}]，兼容行业/概念/地域板块列名"""
    if df is None or df.empty:
        return []
    cols = [c for c in df.columns]
    # 名称列：板块名称 / 地区 / 名称（同花顺、东财通用）
    name_candidates = ['板块名称', '名称', '地区']
    name_k = next((c for c in name_candidates if c in cols), cols[1] if len(cols) > 1 else None)
    # 代码列：仅使用明确的代码列，禁止用涨跌幅等数值列冒充（同花顺无代码列时会误用 cols[2]）
    code_candidates = ['板块代码', '代码']
    code_k = next((c for c in code_candidates if c in cols), None)
    # 涨跌幅列（同花顺可能用 涨跌幅 或 涨幅）
    pct_candidates = ['涨跌幅', '涨幅', '涨跌幅(%)']
    pct_k = next((c for c in pct_candidates if c in cols), cols[5] if len(cols) > 5 else None)
    result = []
    for i, row in df.iterrows():
        name = str(row.get(name_k, '')).strip() if name_k else str(i)
        if code_k:
            code = str(row.get(code_k, '')).strip()
        else:
            # 无代码列时用名称作为唯一标识（同花顺等数据源）
            code = name or f'BK{i + 1}'
        try:
            pct = float(row.get(pct_k, 0) or 0)
        except (TypeError, ValueError):
            pct = 0
        result.append({
            'code': code or str(len(result) + 1),
            'name': name or '--',
            'changePercent': round(pct, 2),
            'netFlow': 0
        })
    return result


def _fetch_sina_industry():
    """新浪申万一级行业板块（行业板块专用，不依赖东财）"""
    codes = ','.join(c[0] for c in SINA_SW_CODES)
    url = f'https://hq.sinajs.cn/list={codes}'
    headers = {
        'Referer': 'https://finance.sina.com.cn/',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    try:
        import requests
        r = requests.get(url, headers=headers, timeout=15)
        r.encoding = r.apparent_encoding or 'gbk'
        text = r.text
    except Exception:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            text = resp.read().decode('gbk', errors='ignore')
    if not text or 'hq_str_' not in text:
        return []
    result = []
    for code, name in SINA_SW_CODES:
        m = re.search(rf'hq_str_{re.escape(code)}="([^"]*)"', text)
        if not m or not m.group(1):
            continue
        parts = m.group(1).split(',')
        if len(parts) < 4:
            continue
        prev, curr = float(parts[2] or 0), float(parts[3] or 0)
        if prev <= 0 or curr <= 0:
            continue
        pct = (curr - prev) / prev * 100
        if abs(pct) > 30:
            continue
        result.append({'code': code, 'name': name, 'changePercent': round(pct, 2), 'netFlow': 0})
    return result


@app.route('/api/sector', methods=['GET'])
def sector():
    """获取板块行情
    Query: type=industry|concept|region
    """
    if not ak:
        return jsonify({'code': -1, 'msg': 'akshare 未安装', 'data': []}), 500

    t = request.args.get('type', 'industry')
    if t not in ('industry', 'concept', 'region'):
        t = 'industry'

    # 行业板块：同花顺 优先 -> 新浪 -> demo
    if t == 'industry':
        for attempt in range(2):
            try:
                df = getattr(ak, 'stock_board_industry_summary_ths', lambda: None)()
                if df is not None and not df.empty:
                    data = _df_to_list(df)
                    if data:
                        return jsonify({'code': 0, 'data': data, 'source': 'ths'})
            except Exception as e1:
                if attempt == 0:
                    time.sleep(1)
                    continue
                traceback.print_exc()
        try:
            data = _fetch_sina_industry()
            if data:
                return jsonify({'code': 0, 'data': data, 'source': 'sina'})
        except Exception:
            pass
        return jsonify({'code': 0, 'data': DEMO_INDUSTRY, 'source': 'demo'})

    # 概念板块：同花顺 优先（summary_ths 或 name_ths）-> 东财
    if t == 'concept':
        for attempt in range(2):
            try:
                df = getattr(ak, 'stock_board_concept_summary_ths', lambda: None)()
                if df is None or df.empty:
                    df = getattr(ak, 'stock_board_concept_name_ths', lambda: None)()
                if df is not None and not df.empty:
                    data = _df_to_list(df)
                    if data:
                        return jsonify({'code': 0, 'data': data, 'source': 'ths'})
            except Exception as e1:
                if attempt == 0:
                    time.sleep(1)
                    continue
                traceback.print_exc()

    # 概念/地域：东财（重试 2 次）
    for attempt in range(2):
        try:
            if t == 'concept':
                df = ak.stock_board_concept_name_em()
            else:
                df = ak.stock_board_area_name_em()
            data = _df_to_list(df)
            if data:
                return jsonify({'code': 0, 'data': data, 'source': 'akshare'})
        except Exception as e:
            if attempt == 0:
                time.sleep(1)
                continue
            traceback.print_exc()
            return jsonify({'code': -1, 'msg': str(e), 'data': []}), 502
    return jsonify({'code': -1, 'msg': '暂无数据', 'data': []}), 502


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'ok': True})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
