"""Audit the original worksheet independently of the Parquet export."""
from pathlib import Path
import pandas as pd
import json
from clean_data import FIELDS, digest, dump

def run(root):
    src = root/'data/JobWanted.xlsx'
    out = root/'data/processed'
    manifest = json.loads((out/'clean-v1/manifest.json').read_text())
    sha = digest(src)
    if sha != manifest['source_sha256']:
        raise ValueError('Rebuild clean-v1 for this workbook')
    sheet = manifest['source_sheet']
    raw = pd.read_excel(src, sheet_name=sheet, dtype=str, keep_default_na=False)
    assert list(raw) == FIELDS and len(raw) == manifest['raw_count']
    profile = dict(sheet=sheet, sha256=sha, rows=len(raw), columns={})
    lines = ['# 原始工作表核查', '', f'JobWanted.xlsx / {sheet}，共 {len(raw):,} 行。SHA-256 `{sha}`。',
             '', '所有字段按文本读取。空单元格按空串读取，空白列含纯空格。疑似占位仅标记，不自动删除。',
             '', '|字段|不同值|空串|空白|首尾空格|疑似占位|', '|---|---:|---:|---:|---:|---:|']
    for col, s in raw.items():
        stripped = s.str.strip()
        counts = [int(x) for x in (s.nunique(), s.eq('').sum(), stripped.eq('').sum(),
                  stripped.ne(s).sum(), stripped.str.lower().isin(['na','n/a','null','none','-','未知','无','面议']).sum())]
        profile['columns'][col] = dict(zip(['distinct','empty','blank','trim','placeholder'], counts),
                                        dtype='string', top10=s.value_counts().head(10).to_dict())
        lines.append('|'+col+'|'+'|'.join(map(str,counts))+'|')
    for col, info in profile['columns'].items():
        lines.extend(['', '## '+col, '', '、'.join(f'{k}（{v}）' for k,v in info['top10'].items())])
    dump(out/'profile.json', profile)
    (root/'docs/data/inventory.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')

if __name__ == '__main__':
    run(Path(__file__).resolve().parents[1])
