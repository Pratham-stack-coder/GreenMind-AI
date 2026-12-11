"""Evaluate one-hour arrival forecasts on two public Azure traces."""
import argparse
import csv
import hashlib
import json
import platform
import re
import sqlite3
import tarfile
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import sklearn
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

DAY = 96
HORIZON = 4
DAYS = 14
BINS = DAYS * DAY
PACKING_HASH = 'af967499c4f2c38bb37f8fbb202768115cff6c2e522272a498a414762d85fe16'


def sha256(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def load_packing(path):
    if sha256(path) != PACKING_HASH:
        raise ValueError('Unexpected Azure Packing archive SHA-256')
    with tempfile.TemporaryDirectory() as directory, zipfile.ZipFile(path) as archive:
        member, = [name for name in archive.namelist() if name.endswith('.sqlite')]
        db = Path(directory) / 'trace.sqlite'
        with archive.open(member) as source, db.open('wb') as dest:
            import shutil
            shutil.copyfileobj(source, dest)
        with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as connection:
            rows = connection.execute(
                'SELECT CAST(starttime * ? AS INTEGER), COUNT(*) FROM vm '
                'WHERE starttime >= 0 AND starttime < ? GROUP BY 1', (DAY, DAYS)
            ).fetchall()
    counts = np.zeros(BINS, dtype=np.int64)
    for index, count in rows:
        counts[index] = count
    return counts, {}


def load_functions(path):
    daily_counts = {}
    row_counts = {}
    with tarfile.open(path, 'r|xz') as archive:
        for member in archive:
            match = re.fullmatch(r'invocations_per_function_md\.anon\.d(\d\d)\.csv', Path(member.name).name)
            if not match or not member.isfile():
                continue
            day = int(match[1])
            if day in daily_counts:
                raise ValueError(f'Duplicate invocation file for day {day}')
            with archive.extractfile(member) as source:
                header = source.readline().decode('utf-8-sig').rstrip('\r\n').split(',')
                if header[-1440:] != list(map(str, range(1, 1441))):
                    raise ValueError(f'Unexpected minute columns for day {day}')
                prefix = len(header) - 1440
                total = np.zeros(1440, dtype=np.int64)
                rows = 0
                while block := source.readlines(8 * 1024 * 1024):
                    payload = b','.join(line.rstrip(b'\r\n').split(b',', prefix)[prefix] for line in block)
                    values = np.fromstring(payload, sep=',', dtype=np.int64)
                    if values.size != len(block) * 1440 or np.any(values < 0):
                        raise ValueError(f'Invalid minute counts for day {day}')
                    total += values.reshape(-1, 1440).sum(axis=0)
                    rows += len(block)
            daily_counts[day] = total.reshape(DAY, 15).sum(axis=1)
            row_counts[day] = rows
    if sorted(daily_counts) != list(range(1, DAYS + 1)):
        raise ValueError('Expected all fourteen invocation files')
    return np.concatenate([daily_counts[day] for day in sorted(daily_counts)]), {'function_rows_by_day': row_counts}


def evaluate(counts):
    origins = np.arange(BINS - HORIZON)
    features = []
    for origin in origins:
        history = counts[max(0, origin - 3):origin + 1]
        phase = 2 * np.pi * (origin % DAY) / DAY
        features.append([counts[origin], history.mean(), history.std(), np.sin(phase),
                         np.cos(phase), origin / DAY])
    features = np.asarray(features)
    target = counts[origins + HORIZON]
    metrics, predictions = [], []
    for day in range(7, DAYS):
        cutoff = day * DAY
        train = origins[:cutoff - HORIZON]
        test = origins[cutoff:cutoff + DAY]
        assert train[-1] + HORIZON < test[0]
        models = {
            'ridge': make_pipeline(StandardScaler(), Ridge(alpha=1.0)),
            'gradient_boosting': GradientBoostingRegressor(
                n_estimators=150, max_depth=3, learning_rate=0.08, random_state=42
            ),
        }
        forecasts = {
            'persistence': counts[test],
            'rolling_mean': np.array([counts[t-3:t+1].mean() for t in test]),
            'daily_naive': counts[test + HORIZON - DAY],
        }
        for name, model in models.items():
            model.fit(features[train], target[train])
            forecasts[name] = np.maximum(0, model.predict(features[test]))
        scale = np.abs(np.diff(counts[:cutoff])).mean()
        for name, forecast in forecasts.items():
            error = forecast - target[test]
            mae = float(np.abs(error).mean())
            metrics.append(dict(day=day + 1, n_train=len(train), n_test=len(test), method=name,
                                mae=mae, rmse=float(np.sqrt(np.mean(error ** 2))),
                                mase=float(mae / scale) if scale else None))
            predictions.extend(dict(day=day + 1, origin=int(t), target_bin=int(t + HORIZON),
                                    method=name, actual=int(target[t]), forecast=float(value))
                               for t, value in zip(test, forecast, strict=True))
    return metrics, predictions


def write_csv(path, rows):
    with path.open('w', newline='') as dest:
        writer = csv.DictWriter(dest, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packing', type=Path, required=True)
    parser.add_argument('--functions', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    manifest = {'python': platform.python_version(), 'numpy': np.__version__,
                'scikit_learn': sklearn.__version__, 'source_sha256': sha256(Path(__file__)),
                'datasets': {}}
    for name, path, loader in [('packing', args.packing, load_packing),
                               ('functions', args.functions, load_functions)]:
        counts, details = loader(path)
        metrics, predictions = evaluate(counts)
        files = {
            'series': [dict(bin=i, count=int(value)) for i, value in enumerate(counts)],
            'folds': metrics, 'predictions': predictions,
        }
        hashes = {}
        for suffix, rows in files.items():
            dest = args.out / f'{name}_{suffix}.csv'
            write_csv(dest, rows)
            hashes[dest.name] = sha256(dest)
        totals = {}
        for method in sorted({row['method'] for row in metrics}):
            folds = [row for row in metrics if row['method'] == method]
            n = sum(row['n_test'] for row in folds)
            totals[method] = {
                'n': n, 'mae': sum(row['mae'] * row['n_test'] for row in folds) / n,
                'rmse': (sum(row['rmse'] ** 2 * row['n_test'] for row in folds) / n) ** 0.5,
                'weighted_fold_mase': sum(row['mase'] * row['n_test'] for row in folds) / n
                if all(row['mase'] is not None for row in folds) else None,
            }
        print(name, json.dumps(totals))
        manifest['datasets'][name] = dict(archive_sha256=sha256(path), bins=len(counts),
                                          count_total=int(counts.sum()), summary=totals,
                                          output_sha256=hashes, **details)
    (args.out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    main()
