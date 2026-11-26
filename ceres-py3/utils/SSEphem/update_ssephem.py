"""Fetch SSEphem data over HTTPS; replace files only after successful parsing."""
from pathlib import Path
import subprocess
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent


def fetch(url):
    with urlopen(url, timeout=60) as response:
        return response.read()


def replace_text(name, text):
    if not text.strip():
        raise ValueError(f'Empty data for {name}')
    target = ROOT / name
    with tempfile.NamedTemporaryFile(mode='w', dir=ROOT, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(text)
    temporary.replace(target)


def LeapSecUpdate():
    text = fetch('https://hpiers.obspm.fr/iers/bul/bulc/Leap_Second.dat').decode('ascii')
    rows = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        mjd, day, month, year, offset = line.split()
        month_name = 'January' if int(month) == 1 else 'July'
        rows.append(f'{int(float(mjd)):9d} {year} {month_name} {int(day)} TAI-UTC = {float(offset):.1f}\n')
    if len(rows) < 20:
        raise ValueError('Incomplete leap-second table')
    replace_text('leapsec.tab', ''.join(rows))


def IersUpdate():
    text = fetch('https://datacenter.iers.org/data/10/finals2000A.data').decode('ascii')
    rows = []
    for line in text.splitlines():
        fields = [line[7:15], line[18:27], line[37:46], line[58:68]]
        if not all(field.strip() for field in fields):
            continue
        for field in fields:
            float(field)
        rows.append(' ' + ' '.join(fields) + '\n')
    if len(rows) < 100:
        raise ValueError('Incomplete Earth-orientation table')
    # Pipelines select a date window from this fixed-width source table.
    replace_text('finals2000A.data', text)
    replace_text('iers.tab', ''.join(rows))


def SSEphemDownload():
    if (ROOT/'DEc403').is_file():
        return  # Keep the existing ephemeris for reproducible reductions.
    base = 'https://ssd.jpl.nasa.gov/ftp/eph/planets/ascii/de403/'
    header = fetch(base+'header.403')
    ephem = fetch(base+'ascp2000.403')
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        directory = Path(tmp)
        source = directory/'asc_cat.403'
        source.write_bytes(header + ephem)
        subprocess.run([str(ROOT/'asc2bin'), str(source), '2451544', '2484394'],
                       cwd=directory, check=True)
        binary = directory/'DEc403'
        if not binary.is_file() or binary.stat().st_size < 100000:
            raise RuntimeError('DE403 conversion failed')
        binary.replace(ROOT/'DEc403')


if __name__ == '__main__':
    SSEphemDownload()
    LeapSecUpdate()
    IersUpdate()
