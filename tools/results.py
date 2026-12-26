"""Import only aggregate values for the public demonstrations. Never copy a run directory."""
from pathlib import Path
import csv
import json
import statistics as stats
import sys

source = Path(sys.argv[1])
cases = Path(__file__).resolve().parents[1] / "web/cases"


def save(case, metrics):
    (cases / case / 'results.json').write_text(json.dumps(metrics, indent=2) + '\n')


def read(folder, name='summary.json'):
    return json.loads((folder / 'results' / name).read_text())


def series(path, skip=1, sep=','):
    return [list(map(float, line.split(sep))) for line in path.read_text().splitlines()[skip:] if line.strip()]


tank = source / '01_agitated_tank'
summary, flow = read(tank), read(tank, 'meanflow.json')
keys = ['unbaffled_dp4', 'baffled_dp4']
for key in keys:
    np = series(tank / f'results/np_time_{key}.csv')
    assert abs(stats.mean(r[2] for r in np if r[0] >= 4) - summary[key]['Np_mean']) < .01
save('agitated-tank', {
    'power': [summary[k]['power_W'] for k in keys],
    'spin': [flow[k]['swirl_fraction'] * 100 for k in keys],
    'depth': [summary[k]['vortex_depth_m'] * 100 for k in keys],
    'np': [summary[k]['Np_mean'] for k in keys],
})

tank = source / '04_seismic_tank'
summary = read(tank)
height, force = [], []
for key in ['plain_dp3p5', 'ring_dp3p5']:
    folder = tank / 'runs' / key / 'post'
    def gauge(loc):
        return series(folder / f'Elev_{loc}_Elevation.csv', 4, ';')
    level = stats.mean(z for _, t, z in gauge('Ei') if t < 3)
    walls = gauge('E') + gauge('W')
    assert abs(max(z for _, t, z in walls) - level - summary[key]['eta_max_shell']) < 1e-6
    height.append(max(z for _, t, z in walls if t > 25) - level)
    force.append(max(abs(r[3]) for r in series(folder / 'Force.csv', 1, ';') if r[1] > 25) / 1000)
plain = summary['plain_dp3p5']
save('seismic-sloshing', {'height': height, 'force': force,
    'peak': [plain['dmax_EC8'], plain['eta_max_shell'], plain['freeboard']]})

chute = source / '05_chute_wear'
s = read(chute)
for i, tag in enumerate(['out_tph', 'feed_tph'], 1):
    values = [r[i] for r in series(chute / 'results/series.csv') if r[0] > 6]
    assert abs(stats.mean(values) - s[tag][0]) < .01
parts = s['wear_share']
save('transfer-chute-wear', {
    'wear': [parts['spoon'], parts['hood'], sum(v for k,v in parts.items() if k not in ('hood','spoon'))],
    'area': [s['half_wear_area_pct'][p] for p in ('spoon','hood')],
    'rate': [s['feed_tph'][0], s['out_tph'][0]], 'spread': [s['feed_tph'][1], s['out_tph'][1]],
    'speed': [s['v_spoon']]})

ore = source / '06_orepass_hangup'
rows = read(ore)['rows']
with (ore / 'results/hangup_probability.csv').open() as f:
    for row, record in zip(rows, csv.DictReader(f), strict=True):
        assert (row['hang'], row['n']) == (int(record['hangups']), int(record['n']))
        assert abs(row['hi'] - float(record['ci_high'])) < .001
assert sum(r['n'] for r in rows) == 110
save('ore-pass-hang-ups', {key: [r[key] * (100 if key in ('p','lo','hi') else 1)
                               for r in rows] for key in ('p','lo','hi','hang','n','grizzly','mouth','ecc')})
